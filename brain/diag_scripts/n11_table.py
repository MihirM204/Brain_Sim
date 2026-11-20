"""N11 table: results/diag/N11_scale.txt from N11_*.json (scale 1 / 2 / 4)."""
import glob, json, os
O = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "diag")
runs = {os.path.basename(p)[4:-5]: json.load(open(p)) for p in sorted(glob.glob(os.path.join(O, "N11_s*.json")))}
order = sorted(runs, key=lambda k: (runs[k]["_scale"], runs[k]["_seed"] != 3, runs[k]["_seed"]))
POPS = ["motor_relay", "motor_l5", "motor_l23", "prefrontal_l23", "deep_nuclei", "pontine", "gpi", "sensory_l23"]
L = ["N11 (review 20 Nov 2026, 07:50): the one-sided brain at rest (run_task's build, task background input, no trial, learning",
     "off), dt 0.05, 4.5 s, measured 0.5-4.5 s. CV400 / CV50 = absolute CV of the population rate in 400 ms windows / 50 ms bins,",
     "(x) = over the counting value; pair r = mean correlation of 50 ms spike counts over 200 random pairs of active cells.", ""]
for k in order:
    r = runs[k]
    L.append(f"== {k}: scale {r['_scale']}, seed {r['_seed']}, {r['_cells']} cells, {r['_wall'] / 60:.0f} min; range "
             + ("OK" if r["_range_ok"] else "OUT: " + ", ".join(r["_out_of_range"])))
    L.append(f"   {'population':<16}{'cells':>6}{'rate':>7}{'CV400':>7}{'(x)':>6}{'CV50':>7}{'(x)':>6}{'pair r':>8}")
    for p in POPS:
        d = r[p]
        L.append(f"   {p:<16}{d['n']:>6}{d['rate']:>7.2f}{d['cv400']:>7.3f}{d['cv400'] / d['cnt400']:>6.1f}{d['cv50']:>7.3f}"
                 f"{d['cv50'] / d['cnt50']:>6.1f}{d['pair_r50']:>8.3f}")
s1 = [runs[k] for k in order if runs[k]["_scale"] == 1.0 and runs[k]["_seed"] == 3]
s4 = [runs[k] for k in order if runs[k]["_scale"] == 4.0 and runs[k]["_seed"] == 3]
if s1 and s4:
    L.append("")
    for p in ("motor_relay", "motor_l5"):
        L.append(f"reading: {p} absolute CV400 scale 4 / scale 1 (seed 3) = {s4[0][p]['cv400']:.3f} / {s1[0][p]['cv400']:.3f} = "
                 f"{s4[0][p]['cv400'] / s1[0][p]['cv400']:.2f}  (finite size ~0.5, dynamics ~1.0; <= 0.65 / >= 0.85 lines)")
open(os.path.join(O, "N11_scale.txt"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
