"""B (review 19 Nov 2026, 23:00): the read-out bench as a comparison tool. Per condition, the excitatory background (--bg)
is adjusted until the L5 floor is 4.5 +- 0.3 Hz (secant on log bg, at most 6 runs of 32 trials; each run is a full
measurement, the accepted one is reported), then the table goes to results/diag/B_bench.txt. Runs `--workers` conditions at
once, one thread each.

    python brain/diag_scripts/b_bench.py --workers 2
"""
import argparse
import json
import math
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "results", "diag")
PY = os.path.expanduser("~/neuro-env/bin/python")
COND = [("B0 default", []), ("B1 basket x0.5", ["--basket-x", "0.5"]), ("B2 L5 leak x0.33", ["--leak-x", "0.33"]),
        ("B3 B1+B2", ["--basket-x", "0.5", "--leak-x", "0.33"]), ("B4 relay->cortex 4", ["--tc", "4"]),
        ("B5 W/L 12/2", ["--w", "12", "--l", "2"]), ("B5 W/L 20/2", ["--w", "20", "--l", "2"])]
TARGET, TOL = 4.5, 0.3
ap = argparse.ArgumentParser()
ap.add_argument("--workers", type=int, default=2)
ap.add_argument("--trials", type=int, default=32)
a = ap.parse_args()
env = dict(os.environ, BRAIN_SCALE="1.0", BRAIN_DT="0.05", BRAIN_LIVE="0")


def run(tag, extra, bg):
    log = os.path.join(OUT, f"B_{tag}_bg{bg:.3f}.out")
    if os.path.exists(log):                                   # finished earlier (restart with more workers): reuse
        for ln in open(log):
            if ln.startswith("N8 ") and '"budget"' in ln:
                return json.loads(ln[3:])
    cmd = [PY, "brain/diag_scripts/readout_bench.py", "--trials", str(a.trials), "--threads", "1", "--bg", f"{bg:.4f}",
           "--name", tag] + extra
    with open(log, "w") as f:
        subprocess.run(cmd, cwd=ROOT, env=env, stdout=f, stderr=subprocess.STDOUT)
    for ln in open(log):
        if ln.startswith("N8 "):
            return json.loads(ln[3:])
    raise RuntimeError(f"{tag} bg {bg}: no result, see {log}")


def condition(c):
    name, extra = c
    tag = name.split()[0] + "_" + "_".join(x.strip("-") for x in extra) if extra else name.split()[0]
    pts, bg = [], 1.0
    for it in range(6):
        res = run(tag, extra, bg)
        pts.append((bg, res["l5_rest"], res))
        print(f"{name}: bg {bg:.3f} -> floor {res['l5_rest']:.2f} Hz", flush=True)
        if abs(res["l5_rest"] - TARGET) <= TOL:
            return name, res, pts
        if len(pts) == 1:
            bg = bg * (TARGET / res["l5_rest"]) ** 1.5          # first guess: floor ~ bg^(2/3)
        else:
            (b0, f0, _), (b1, f1, _) = pts[-2], pts[-1]
            slope = (math.log(f1) - math.log(f0)) / (math.log(b1) - math.log(b0)) if b1 != b0 and f1 != f0 else 0.67
            slope = slope if slope > 0.05 else 0.67
            bg = b1 * math.exp((math.log(TARGET) - math.log(f1)) / slope)
        bg = min(max(bg, 0.02), 4.0)
    best = min(pts, key=lambda p: abs(p[1] - TARGET))
    return name, dict(best[2], floor_not_reached=True), pts


with ThreadPoolExecutor(a.workers) as ex:
    rows = list(ex.map(condition, COND))
L = ["B bench (review 19 Nov 2026, 23:00): motor_cortex alone, dt 0.05, scale 1.0, 32 trials, seed 1; excitatory background",
     "adjusted per condition so the L5 floor is 4.5 +- 0.3 Hz. Conductance budget in uS*Hz per L5 cell (sum of weight x presynaptic",
     "rate over every input, generated ones included). A comparison tool, not a model of the brain.",
     "",
     f"{'condition':<22}{'bg':>6}{'floor':>7}{'win/lose Hz':>14}{'ratio':>7}{'SD':>6}{'dist':>7}{'rest spl':>9}"
     f"{'E rest':>8}{'I rest':>8}{'E w/l':>14}{'I w/l':>14}{'I/E':>6}"]
for name, r_, pts in rows:
    b = r_["budget"]
    L.append(f"{name:<22}{r_['bg']:>6.2f}{r_['l5_rest']:>7.2f}{r_['winner']:>7.2f}/{r_['loser']:<6.2f}{r_['ratio']:>7.2f}"
             f"{r_['sd_log']:>6.2f}{r_['distance']:>7.2f}{100 * r_['rest_splits']:>8.0f}%{b['E_rest']:>8.3f}{b['I_rest']:>8.3f}"
             f"{b['E_winner']:>7.3f}/{b['E_loser']:<6.3f}{b['I_winner']:>7.3f}/{b['I_loser']:<6.3f}{b['I_rest'] / max(b['E_rest'], 1e-9):>6.1f}"
             + ("  (floor not reached: " + ", ".join(f"bg {p[0]:.2f}->{p[1]:.2f}" for p in pts) + ")" if r_.get("floor_not_reached") else ""))
open(os.path.join(OUT, "B_bench.txt"), "w").write("\n".join(L) + "\n")
json.dump([r_ for _, r_, _ in rows], open(os.path.join(OUT, "B_bench.json"), "w"), indent=1)
print("\n".join(L))
