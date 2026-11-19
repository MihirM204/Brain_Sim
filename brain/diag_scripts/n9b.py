"""N9b (review 20 Nov 2026, 04:00): where does the deep-nuclear synchrony come from? One change at a time in the N9 assembly
(thalamus + motor_cortex + basal_ganglia + brainstem + cerebellum); the relay is kept within 6-8 Hz: if a change moves it out,
the run is repeated with the deep -> relay weight scaled to bring it back (up to 3 tries; said in the table). Jobs start when
the cores allow (n9 / bench runs at 1 thread, a probe_decision run counted as 8). Appends its table to N9_volleys.txt.
"""
import json, os, subprocess, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(HERE); O = os.path.join(HERE, "results", "diag"); PY = os.path.expanduser("~/neuro-env/bin/python")
M = ["--extra-modules", "basal_ganglia,brainstem,cerebellum"]
DR = "L.cerebellum.deep_nuclear->L.thalamus:cerebellar_motor"
COND = [("base", []),
        ("m1 mossy->deep off", ["--scale", "M.brainstem.pontine->L.cerebellum:mossy|pontine|deep_nuclear=0"]),
        ("m2 Purkinje->deep x0.5", ["--scale", "purkinje->deep_nuclear=0.5"]),
        ("m3 mossy->granule off", ["--scale", "M.brainstem.pontine->L.cerebellum:mossy|pontine|granule=0"]),
        ("m4 deep->relay 2k, w/2", ["--pathway", "deep_nuclear:cerebellar_motor:k=8,scale=0.5"]),
        ("m5 deep noise rate x3", ["--stim-rate", "noise->deep_nuclear=3"]),
        ("m6 deep->relay delay 2-8", ["--pathway", "deep_nuclear:cerebellar_motor:delay=2.0-8.0"])]
env = dict(os.environ, BRAIN_SCALE="1.0", BRAIN_DT="0.05", BRAIN_LIVE="0")


def busy():
    ps = subprocess.run(["ps", "-eo", "command"], capture_output=True, text=True).stdout.splitlines()
    n = sum(1 for l in ps if "n9_volleys.py" in l and "python" in l.lower() and "grep" not in l)
    n += sum(1 for l in ps if "readout_bench.py" in l and "python" in l.lower())
    n += 8 * any("probe_decision.py" in l and "Python" in l for l in ps)
    return n


def run(tag, extra):
    while busy() >= 10:
        time.sleep(30)
    log = os.path.join(O, f"N9b_{tag}.out")
    subprocess.run([PY, "brain/diag_scripts/n9_volleys.py", "--name", tag, "--threads", "1"] + M + extra, cwd=ROOT, env=env,
                   stdout=open(log, "w"), stderr=subprocess.STDOUT)
    for ln in open(log):
        if ln.startswith("N9 {"):
            return json.loads(ln[3:])
    raise RuntimeError(f"{tag}: see {log}")


def condition(i_c):
    i, (name, extra) = i_c
    time.sleep(5 * i)                      # stagger the slot checks
    tag = name.split()[0]
    f, tries = 1.0, []
    for it in range(4):
        ex = extra + (["--scale", f"{DR}={f:.3f}"] if f != 1.0 else [])
        res = run(f"{tag}_f{f:.3f}", ex)
        tries.append((f, res["relay"]))
        if 6.0 <= res["relay"] <= 8.0 or name == "base":
            return name, res, f, tries
        f = f * (7.0 / max(res["relay"], 0.3)) ** (1 / 2.3)
    return name, dict(res, relay_not_matched=True), f, tries


with ThreadPoolExecutor(len(COND)) as ex:
    rows = list(ex.map(condition, enumerate(COND)))
L = ["", "N9b (review 20 Nov 2026, 04:00): one change at a time in the N9 assembly, relay kept within 6-8 Hz by scaling deep -> relay",
     "(f = that factor; 1 = not needed). deep sync = CV of the deep-nuclear population count in 5 ms bins / its counting value.",
     f"{'condition':<26}{'f':>6}{'deep Hz':>8}{'deep sync':>10}{'relay':>7}{'CV50':>6}{'CV400':>7}{'(cnt)':>6}{'r rel-L5':>9}{'L5':>6}"
     f"{'pont sync':>10}{'Purk Hz':>8}"]
for name, r, f, tries in rows:
    L.append(f"{name:<26}{f:>6.2f}{r.get('deep_rate', float('nan')):>8.1f}{r.get('deep_sync', float('nan')):>10.2f}{r['relay']:>7.2f}"
             f"{r['cv50']:>6.2f}{r['cv400']:>7.2f}{r['cv400_count']:>6.2f}{r['corr_relay_l5']:>9.2f}{r['l5']:>6.2f}"
             f"{r.get('pontine_sync', float('nan')):>10.2f}{r.get('purkinje_rate', float('nan')):>8.1f}"
             + (f"  tries: " + ", ".join(f"f {a:.2f} -> {b:.2f} Hz" for a, b in tries) if len(tries) > 1 else "")
             + ("  (relay not matched)" if r.get("relay_not_matched") else ""))
open(os.path.join(O, "N9_volleys.txt"), "a").write("\n".join(L) + "\n")
json.dump([dict(r, cond=n, f=f) for n, r, f, _ in rows], open(os.path.join(O, "N9b.json"), "w"), indent=1)
print("\n".join(L))
