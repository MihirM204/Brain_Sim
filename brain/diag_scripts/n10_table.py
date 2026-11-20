"""N10 table from N10_<name>.json files: python3 n10_table.py NAME [NAME ...] -> results/diag/N10_synchrony.txt"""
import json, os, sys
O = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "diag")
names = sys.argv[1:]
D = {n: json.load(open(os.path.join(O, f"N10_{n}.json"))) for n in names if os.path.exists(os.path.join(O, f"N10_{n}.json"))}
POPS = [f"L.{a}_cortex.{l}" for a in ("sensory", "association", "prefrontal", "motor") for l in ("l23", "l5")] + \
       [f"R.{a}_cortex.l23" for a in ("sensory", "motor")] + \
       ["L.thalamus.sensory_relay", "L.thalamus.motor_relay", "L.thalamus.mediodorsal_relay", "L.thalamus.reticular",
        "L.cerebellum.deep_nuclear", "M.brainstem.pontine", "L.basal_ganglia.gpi"]
L = ["N10 (review 20 Nov 2026, 06:00): waking state of the two-sided brain, 4 s, no stimulus, dt 0.05, scale 1.0, measured 0.5-4 s.",
     "Per population: rate (Hz); CV of the population count in 50 ms bins and in 400 ms windows, each / its counting value",
     "(x = CV / count: 1 = independent Poisson cells; > 3 = volleys). 'cortex synchrony' = run_brain's number (sensory L2/3,",
     "CV of the 10 ms count over 0.5-2 s, mean of both sides; not normalised by its counting value).", ""]
L.append("commits: " + "; ".join(f"{n} (dt {D[n]['_dt']}, cortex synchrony {D[n]['_cortex_synchrony_run_brain']:.2f})" for n in D))
L.append("")
L.append(f"{'population':<32}" + "".join(f"{n:>34}" for n in D))
L.append(f"{'':<32}" + "".join(f"{'rate  CV50 (x)    CV400 (x)':>34}" for n in D))
for p in POPS:
    row = f"{p:<32}"
    for n in D:
        s = D[n].get(p)
        row += f"{'-':>34}" if s is None else f"{s['rate']:>8.2f}{s['cv50']:>6.2f} ({s['cv50'] / s['cnt50']:>4.1f}){s['cv400']:>7.2f} ({s['cv400'] / s['cnt400']:>4.1f})"
    L.append(row)
open(os.path.join(O, "N10_synchrony.txt"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
