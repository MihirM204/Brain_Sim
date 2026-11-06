"""
Display helpers shared by all stages.

- Silences NEURON's "no DISPLAY environment variable" warning (it looks for
  an X11 window these scripts never use). Import this module BEFORE neuron.
- ProgressBar: one self-updating line in Terminal with %, ETA and live stats.
- LiveDashboard: optional window (--live) that plots the network as it runs.
"""
import os
import sys
import time

os.environ.setdefault("NEURON_MODULE_OPTIONS", "-nogui")


def use_backend(live):
    """Pick the matplotlib backend before pyplot is imported anywhere."""
    if live:
        os.environ["BRAINSIM_BACKEND"] = "macosx" if sys.platform == "darwin" else "TkAgg"
    else:
        os.environ.setdefault("BRAINSIM_BACKEND", "Agg")


def _fmt(sec):
    sec = max(0, int(sec))
    if sec >= 3600:
        return f"{sec // 3600}h{sec % 3600 // 60:02d}m"
    if sec >= 60:
        return f"{sec // 60}m{sec % 60:02d}s"
    return f"{sec}s"


class ProgressBar:
    """
    bar = ProgressBar(total, label="simulating")
    bar.update(done, phase="train", info="E 4.1 Hz")
    bar.close()
    In a real terminal the line redraws in place; when output is piped to a
    file it prints a plain line every 10% instead.
    """

    def __init__(self, total, label="", width=20):
        self.total, self.label, self.width = total, label, width
        self.t0 = time.perf_counter()
        self.tty = sys.stdout.isatty()
        self._last_decile = -1
        self._last_draw = 0.0

    def update(self, done, phase="", info=""):
        frac = min(1.0, done / self.total) if self.total else 1.0
        el = time.perf_counter() - self.t0
        eta = el / frac * (1 - frac) if frac > 0.002 else float("nan")
        eta_s = _fmt(eta) if eta == eta else "--"
        if self.tty:
            now = time.perf_counter()
            if now - self._last_draw < 0.2 and frac < 1:
                return
            self._last_draw = now
            n = int(frac * self.width)
            bar = "█" * n + "░" * (self.width - n)
            head = f"{self.label} {phase}".strip()
            line = (f"\r  {head:<19} {bar} {frac:6.1%}  "
                    f"{_fmt(el):>6} in, ~{eta_s:>6} left  {info}")
            try:
                line = line[: os.get_terminal_size().columns - 1]
            except OSError:
                pass
            sys.stdout.write(line)
            sys.stdout.write("\033[K")
            sys.stdout.flush()
        else:
            dec = int(frac * 10)
            if dec != self._last_decile:
                self._last_decile = dec
                print(f"  {self.label} {phase} {frac:5.0%}  elapsed {_fmt(el)}  "
                      f"left {eta_s}  {info}", flush=True)

    def close(self, msg=""):
        el = time.perf_counter() - self.t0
        if self.tty:
            sys.stdout.write("\r\033[K")
        print(f"  {self.label} done in {_fmt(el)}" + (f"  {msg}" if msg else ""), flush=True)


class LiveDashboard:
    """
    A window that updates after every trial:
      - firing rate of the network over time
      - mean input weight of each pattern group (learning in action)
      - response to each pattern in the most recent test trials
    """

    def __init__(self, patterns, colors, title):
        import matplotlib.pyplot as plt
        self.plt = plt
        plt.ion()
        self.patterns, self.colors = patterns, colors
        self.fig, axes = plt.subplots(1, 3, figsize=(14, 4.2))
        self.ax_rate, self.ax_w, self.ax_resp = axes
        self.fig.suptitle(title)
        self.t, self.rE, self.rI = [], [], []
        self.wt, self.w = [], {p: [] for p in patterns}
        self.resp = {ph: {p: [] for p in patterns} for ph in ("pre", "post")}
        self.ax_rate.set(xlabel="simulated time (s)", ylabel="mean rate (Hz)",
                         title="Network activity")
        self.ax_w.set(xlabel="simulated time (s)", ylabel="mean input weight (uS)",
                      title="Learning: input weights by pattern")
        self.ax_resp.set(ylabel="mean E rate during pattern (Hz)",
                         title="Response to each pattern")
        self.fig.tight_layout()
        plt.show(block=False)
        plt.pause(0.05)

    def add_activity(self, t_s, rate_e, rate_i):
        self.t.append(t_s); self.rE.append(rate_e); self.rI.append(rate_i)

    def add_weights(self, t_s, w_by_pattern):
        self.wt.append(t_s)
        for p in self.patterns:
            self.w[p].append(w_by_pattern[p])

    def add_response(self, phase, pattern, rate):
        if phase in self.resp:
            self.resp[phase][pattern].append(rate)

    def draw(self, phase=""):
        if not self.plt.fignum_exists(self.fig.number):
            return  # window closed: keep simulating without it
        a = self.ax_rate
        a.cla()
        a.plot(self.t, self.rE, c="#c0392b", lw=1, label="excitatory")
        a.plot(self.t, self.rI, c="#2471a3", lw=1, label="inhibitory")
        a.set(xlabel="simulated time (s)", ylabel="mean rate (Hz)",
              title=f"Network activity ({phase})")
        a.legend(fontsize=8, loc="upper left")

        a = self.ax_w
        a.cla()
        for p in self.patterns:
            a.plot(self.wt, self.w[p], c=self.colors[p], lw=1.5, label=p)
        a.set(xlabel="simulated time (s)", ylabel="mean input weight (uS)",
              title="Learning: input weights by pattern")
        a.legend(fontsize=8, loc="upper left")

        a = self.ax_resp
        a.cla()
        x = range(len(self.patterns))
        for j, ph in enumerate(("pre", "post")):
            vals = [sum(v) / len(v) if v else 0 for v in
                    (self.resp[ph][p] for p in self.patterns)]
            a.bar([i + (j - 0.5) * 0.38 for i in x], vals, 0.36,
                  color=["#bbb", "#333"][j], label="before" if ph == "pre" else "after")
        a.set(xticks=list(x), xticklabels=self.patterns,
              ylabel="mean E rate during pattern (Hz)", title="Response to each pattern")
        a.legend(fontsize=8)
        self.fig.tight_layout()
        self.fig.canvas.draw_idle()
        self.plt.pause(0.001)

    def finish(self):
        if self.plt.fignum_exists(self.fig.number):
            self.plt.ioff()
            print("  Live window still open: close it to exit.")
            self.plt.show()
