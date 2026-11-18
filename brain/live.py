"""
Live activity feed: while any simulation runs, write what the cells are
doing to `brain/results/live/` so the viewer can show it as it happens.

    python brain/live_view.py        # in a second terminal: opens the viewer

`regions.base.simulate()` calls `attach()` once and the returned feed after
every chunk. Two small JSON files are kept up to date:

  meta.json    the network being simulated: a sample of the cells with a
               position each (one continuous brain, top view), their type,
               and a sample of the real synaptic connections between them
  frames.json  the last few hundred ms of simulated time: every spike of
               the sampled cells, the mean rate of every population, and a
               line of text about what the run is doing

The feed never stops a run: any error in it is printed once and the feed
switches itself off. `BRAIN_LIVE=0` turns it off altogether.

To keep a whole run for a replay, name a folder: `BRAIN_LIVE_RECORD=replay/my_run`
(inside brain/results/ unless the path is absolute) gets meta.json, every frame
of the run in frames.jsonl (one frame per line, appended as the run goes) and,
at the end, learn.json. `BRAIN_LIVE_KEEP_MS` changes how much simulated time
frames.json itself keeps (600 ms).
"""
import json
import os
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results", "live")
MAX_CELLS = int(os.environ.get("BRAIN_LIVE_CELLS", 5000))    # cells drawn (sampled evenly from every population)
MAX_EDGES = int(os.environ.get("BRAIN_LIVE_EDGES", 6000))    # synaptic connections drawn
try:
    KEEP_MS = float(os.environ.get("BRAIN_LIVE_KEEP_MS", 600.0))   # simulated time kept in frames.json
except ValueError:
    KEEP_MS = 600.0
RECORD = os.environ.get("BRAIN_LIVE_RECORD", "")     # a folder: keep every frame of the run there (see above)
WRITE_EVERY = 0.2        # s of wall time between writes

MODULATORS = ("dopamine", "noradrenaline", "serotonin", "acetylcholine")
NICE = {"prefrontal_cortex": "Prefrontal cortex", "motor_cortex": "Motor cortex", "sensory_cortex": "Sensory cortex",
        "association_cortex": "Association cortex", "basal_ganglia": "Basal ganglia", "thalamus": "Thalamus",
        "hippocampus": "Hippocampus", "cerebellum": "Cerebellum", "brainstem": "Brainstem"}

# ---- one continuous brain, seen from above: x = left (-) to right (+), y = front (-) to back (+).
# The cortex is a ribbon along the outer edge of each hemisphere, layer 2/3 outermost; the
# deep nuclei sit inside it; the cerebellum behind; the brainstem on the midline.
RIBBON = {"prefrontal_cortex": (-82, -44), "motor_cortex": (-40, -9), "sensory_cortex": (-5, 27),
          "association_cortex": (31, 80)}                      # degrees along the hemisphere's edge, front to back
DEPTH = {"l23": 0.97, "l4": 0.90, "l5": 0.84, "l6": 0.78}       # how deep each layer sits (1 = surface)
NUCLEI = {"basal_ganglia": (0.43, -0.27, 0.19), "thalamus": (0.19, 0.08, 0.13), "hippocampus": (0.44, 0.44, 0.15),
          "cerebellum": (0.40, 1.55, 0.30), "brainstem": (0.0, 0.98, 0.15)}   # (x, y, radius), right side
X0, A, B = 0.07, 0.95, 1.30

_note = {"text": ""}
_learn = {}
_feeds = {}


def note(text):
    """A line of text for the viewer (which trial, which phase, the score...)."""
    _note["text"] = str(text)


def _layout(module, side, pop_name, k_pop, n_pops, n, rng):
    """Positions for n cells of one population."""
    sgn = -1.0 if side == "L" else 1.0
    if module in RIBBON:
        a0, a1 = RIBBON[module]
        phi = np.radians(rng.uniform(a0, a1, n))
        if pop_name in DEPTH:
            rho = DEPTH[pop_name] + rng.normal(0, 0.012, n)
        else:                                   # interneurons: scattered through the depth
            rho = rng.uniform(0.76, 0.99, n)
        x, y = X0 + A * rho * np.cos(phi), B * rho * np.sin(phi)
    else:
        cx, cy, rad = NUCLEI.get(module, (0.3, 0.0, 0.2))
        ang = 2 * np.pi * k_pop / max(n_pops, 1) + 0.6
        off = 0.0 if n_pops == 1 else 0.52 * rad
        px, py = cx + off * np.cos(ang), cy + off * np.sin(ang)
        sig = rad * (0.24 if n_pops > 1 else 0.4)
        x, y = px + rng.normal(0, sig, n), py + rng.normal(0, sig, n)
    if side == "M":
        return x, y
    return sgn * np.abs(x) if module in RIBBON else sgn * x, y


def learning(results, weights=None, n_trials=None, dopamine=None):
    """What the viewer needs to show learning. Call once per trial.
    results: one entry per finished trial, "good" / "bad" / "none";
    weights: mean w/w0 of the stimulus -> go-cell synapses, {"A1": .., "A2": .., "B1": .., "B2": ..}
    (stimulus A or B onto the cells of action 1 or 2); n_trials: length of the run."""
    try:
        _learn["results"] = [str(r) for r in results][-600:]
        _learn["n_trials"] = n_trials
        if dopamine is not None:
            _learn["dopamine"] = round(float(dopamine), 3)
        if weights:
            w = {k: round(float(v), 3) for k, v in weights.items()}
            _learn["weights"] = w
            hist = _learn.setdefault("pref", [])
            if len(hist) < len(results):        # learned preference: right pairings minus wrong ones
                hist.append(round((w["A1"] - w["A2"] + w["B2"] - w["B1"]) / 2.0, 3))
            del hist[:-600]
    except Exception:
        pass


def reset_learning():
    _learn.clear()


class Feed:
    def __init__(self, regions, name="brain", tstop=None):
        self.regions = list(regions)
        self.name, self.tstop = name, tstop
        self.ok = True
        self.frames, self.seq, self.t_last, self.wall_last_write = [], 0, 0.0, 0.0
        os.makedirs(OUT, exist_ok=True)
        rng = np.random.default_rng(11)
        pops = [(r, p) for r in self.regions for p in r.pops.values()]
        total = sum(p.n for _, p in pops)
        frac = min(1.0, MAX_CELLS / max(total, 1))
        self.pops, self.maps, self.ptr = [], [], []
        xs, ys, pop_of = [], [], []
        reg_meta, first = [], 0
        for ri, r in enumerate(self.regions):
            module = getattr(r, "module", r.name.split(".")[-1])
            side = getattr(r, "side", "L")
            reg_meta.append({"name": r.name, "module": module, "side": side, "label": NICE.get(module, module)})
            plist = list(r.pops.values())
            for k, p in enumerate(plist):
                shown = int(min(p.n, max(4, round(p.n * frac))))
                idx = np.sort(rng.choice(p.n, size=shown, replace=False)) if shown < p.n else np.arange(p.n)
                m = np.full(p.n, -1, dtype=np.int64)
                m[idx] = first + np.arange(shown)
                x, y = _layout(module, side, p.name, k, len(plist), shown, rng)
                kind = "M" if p.name in MODULATORS else ("I" if p.kind == "I" else "E")
                self.pops.append({"region": ri, "name": p.name, "kind": kind, "n": int(p.n), "shown": shown, "first": first})
                self.maps.append(m)
                self.ptr.append(int(p.spk_t.size()))
                xs.append(x); ys.append(y); pop_of += [len(self.pops) - 1] * shown
                first += shown
        self._pop_objs = [p for _, p in pops]
        pop_index = {id(p): i for i, p in enumerate(self._pop_objs)}
        # a sample of the real connections, half of them between regions
        near, far = [], []
        for r in self.regions:
            for label, metas in r.nc_meta.items():
                if not metas:
                    continue
                take = rng.choice(len(metas), size=min(len(metas), 400), replace=False)
                for j in take:
                    pre, i, post, jj = metas[int(j)]
                    a, b = pop_index.get(id(pre)), pop_index.get(id(post))
                    if a is None or b is None:
                        continue
                    na, nb = self.maps[a][i], self.maps[b][jj]
                    if na < 0 or nb < 0:
                        continue
                    (far if pre.region is not post.region else near).append((int(na), int(nb)))
        rng.shuffle(near); rng.shuffle(far)
        n_far = min(len(far), MAX_EDGES // 2)
        edges = far[:n_far] + near[:MAX_EDGES - n_far]
        meta = {"name": name, "created": time.time(), "cells_total": int(total), "cells_shown": int(first),
                "tstop": tstop, "regions": reg_meta, "pops": self.pops,
                "x": np.round(np.concatenate(xs), 4).tolist() if xs else [],
                "y": np.round(np.concatenate(ys), 4).tolist() if ys else [],
                "pop": pop_of, "edges": edges}
        self._write("meta.json", meta)
        self.created = meta["created"]
        self.rec, self.rec_dir = None, None
        if RECORD:
            try:
                self.rec_dir = RECORD if os.path.isabs(RECORD) else os.path.join(HERE, "results", RECORD)
                os.makedirs(self.rec_dir, exist_ok=True)
                with open(os.path.join(self.rec_dir, "meta.json"), "w") as f:
                    json.dump(meta, f, separators=(",", ":"))
                self.rec = open(os.path.join(self.rec_dir, "frames.jsonl"), "w")
                print(f"[live feed: recording every frame to {self.rec_dir}]")
            except Exception as e:
                self.rec = None
                print(f"[live recording not started: {type(e).__name__}: {e}]")

    def _write(self, fname, obj):
        tmp = os.path.join(OUT, fname + ".tmp")
        with open(tmp, "w") as f:
            json.dump(obj, f, separators=(",", ":"))
        os.replace(tmp, os.path.join(OUT, fname))

    def __call__(self, t, final=False):
        if not self.ok:
            return
        try:
            nodes, times, rates = [], [], []
            dt = max(t - self.t_last, 1e-9)
            for i, p in enumerate(self._pop_objs):
                n_now = int(p.spk_t.size())
                if n_now < self.ptr[i]:              # vectors were cleared by a new finitialize
                    self.ptr[i] = 0
                if n_now > self.ptr[i]:
                    ts = p.spk_t.as_numpy()[self.ptr[i]:n_now]
                    ids = p.spk_id.as_numpy()[self.ptr[i]:n_now].astype(np.int64) - int(p.gids[0])
                    rates.append(round(len(ts) / p.n / dt * 1000.0, 2))
                    sh = self.maps[i][ids]
                    keep = sh >= 0
                    nodes.append(sh[keep]); times.append(ts[keep])
                else:
                    rates.append(0.0)
                self.ptr[i] = n_now
            if t < self.t_last:                      # a new run on the same network
                self.frames = []
            nodes = np.concatenate(nodes) if nodes else np.zeros(0, dtype=np.int64)
            times = np.concatenate(times) if times else np.zeros(0)
            self.seq += 1
            self.frames.append({"seq": self.seq, "t0": round(self.t_last, 2), "t1": round(float(t), 2), "wall": time.time(),
                                "n": nodes.tolist(), "t": np.round(times, 1).tolist(), "rates": rates,
                                "note": _note["text"]})
            self.t_last = float(t)
            if self.rec is not None:
                self._record(final)
            while len(self.frames) > 1 and self.frames[-1]["t1"] - self.frames[0]["t0"] > KEEP_MS:
                self.frames.pop(0)
            now = time.time()
            if final or now - self.wall_last_write >= WRITE_EVERY:
                self.wall_last_write = now
                self._write("frames.json", {"created": self.created, "name": self.name, "tstop": self.tstop,
                                            "done": bool(final), "frames": self.frames,
                                            "learn": _learn or None})
        except Exception as e:                       # never stop a run for the viewer
            self.ok = False
            print(f"[live feed switched off: {type(e).__name__}: {e}]")

    def _record(self, final):
        """Append the newest frame to the recording; a failure here ends the recording, not the feed."""
        try:
            self.rec.write(json.dumps(self.frames[-1], separators=(",", ":")) + "\n")
            self.rec.flush()
            if final:
                with open(os.path.join(self.rec_dir, "learn.json"), "w") as f:
                    json.dump({"name": self.name, "tstop": self.tstop, "learn": _learn or None}, f, separators=(",", ":"))
        except Exception as e:
            self.rec = None
            print(f"[live recording stopped: {type(e).__name__}: {e}]")

    def close(self):
        self(self.t_last, final=True)


def attach(regions, name="brain", tstop=None):
    """The feed for this set of regions (made once per network, reused when the
    same network is run again in segments), or None when switched off."""
    if os.environ.get("BRAIN_LIVE", "1") == "0":
        return None
    try:
        key = tuple(id(r) for r in regions)
        f = _feeds.get(key)
        if f is None:
            _feeds.clear()
            f = _feeds[key] = Feed(regions, name, tstop)
        else:
            f.name, f.tstop = name, tstop
        return f
    except Exception as e:
        print(f"[live feed not started: {type(e).__name__}: {e}]")
        return None
