"""
Measure how fast and how big the stage 4 network can run on this machine.

Times a short simulation at a few sizes (each in a fresh process so memory
readings are clean), then extrapolates to a full stage 4 experiment.

Run:  python benchmark.py                 # uses all cores
      python benchmark.py --threads 10 --sizes 500 1000 2000 4000
"""
import argparse
import json
import os
import resource
import subprocess
import sys
import time

import progress  # noqa: F401  (child processes inherit the no-DISPLAY setting)

PROBE = r"""
import json, resource, sys, time
from neuron import h
import stage4_competition as s4
n, threads, tsim = int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3])
t0 = time.perf_counter()
net = s4.build_all(n, 1, threads, show=False)
build = time.perf_counter() - t0
rng = net["rng"]
proto, tstop = s4.make_protocol(rng)
times = s4.input_spike_times(proto, tstop, rng)   # only spikes < tsim are queued
h.dt = 0.025
h.finitialize(-65)
for trig, ts in zip(net["triggers"], times):
    for t in ts:
        if t < tsim:
            trig.event(t)
import stage3_learning as s3
s3.set_learning(net, True)
t0 = time.perf_counter()
h.continuerun(tsim)
run = time.perf_counter() - t0
rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
rss_mb = rss / 1e6 if sys.platform == "darwin" else rss / 1e3
print(json.dumps(dict(n=n, build=build, run=run, tsim=tsim, rss_mb=rss_mb,
                      protocol_s=tstop / 1000)))
"""


def total_ram_gb():
    try:
        if sys.platform == "darwin":
            out = subprocess.check_output(["sysctl", "-n", "hw.memsize"])
            return int(out) / 1e9
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1e9
    except Exception:
        return float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--threads", type=int, default=os.cpu_count())
    ap.add_argument("--sizes", type=int, nargs="+", default=[500, 1000, 2000])
    ap.add_argument("--tsim", type=float, default=300.0, help="ms simulated per probe")
    ap.add_argument("--budget-min", type=float, default=30.0,
                    help="longest acceptable stage 4 run, minutes")
    a = ap.parse_args()

    here = os.path.dirname(os.path.abspath(__file__))
    ram = total_ram_gb()
    print(f"Machine: {os.cpu_count()} cores, {ram:.0f} GB RAM; using {a.threads} threads\n")
    print(f"{'cells':>7}{'build s':>9}{'sec per sim-sec':>17}{'peak RAM':>11}")
    rows = []
    for n in a.sizes:
        out = subprocess.run([sys.executable, "-c", PROBE, str(n), str(a.threads), str(a.tsim)],
                             cwd=here, capture_output=True, text=True)
        line = [l for l in out.stdout.splitlines() if l.startswith("{")]
        if not line:
            print(f"{n:>7}  failed:\n{out.stderr[-800:]}")
            continue
        r = json.loads(line[0])
        r["per_sim_s"] = r["run"] / (r["tsim"] / 1000)
        rows.append(r)
        print(f"{n:>7}{r['build']:9.1f}{r['per_sim_s']:17.1f}{r['rss_mb'] / 1000:9.2f} GB")

    if len(rows) < 2:
        sys.exit("Need at least two successful sizes to extrapolate.")

    # cost and memory both grow ~linearly with cell count (density is fixed)
    import numpy as np
    n = np.array([r["n"] for r in rows], float)
    tps = np.polyfit(n, [r["per_sim_s"] for r in rows], 1)
    mem = np.polyfit(n, [r["rss_mb"] for r in rows], 1)
    proto_s = rows[0]["protocol_s"]

    print(f"\nEstimated full stage 4 experiment ({proto_s:.0f} s of simulated time):")
    print(f"{'cells':>8}{'run time':>12}{'peak RAM':>11}")
    best = None
    for target in (2000, 5000, 10000, 20000, 50000, 100000):
        minutes = max(np.polyval(tps, target), 0) * proto_s / 60
        gb = max(np.polyval(mem, target), 0) / 1000
        fits = gb < 0.7 * ram
        flag = "" if fits else "   (too much RAM)"
        print(f"{target:>8}{minutes:10.0f} m{gb:9.1f} GB{flag}")
        if fits and minutes <= a.budget_min:
            best = target
    if best:
        print(f"\nLargest size within {a.budget_min:.0f} minutes: --cells {best}")
        print(f"  python stage4_competition.py --cells {best} --threads {a.threads}")
    else:
        print(f"\nNothing fits in {a.budget_min:.0f} minutes; try --cells 1000.")


if __name__ == "__main__":
    main()
