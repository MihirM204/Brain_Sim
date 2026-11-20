"""N13 table: results/diag/N13_cerebellum.txt from N13_<tag>_seed<s>.json (k1 on in every run except base)."""
import glob, json, os
O = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "diag")
ORDER = ["base", "k1", "k1c1", "k1c2", "k1c3", "k1c4"]
POPS = ["granule", "golgi", "purkinje", "deep_nuclei", "pontine", "motor_relay", "motor_l23", "motor_l5"]
R = {}
for p in glob.glob(os.path.join(O, "N13_*_seed*.json")):
    tag = os.path.basename(p)[4:].rsplit("_seed", 1)[0]
    d = json.load(open(p)); R.setdefault(tag, {})[d["_seed"]] = d
L = ["N13 (review 20 Nov 2026, 12:15): the cerebellar output, one-sided brain at rest, scale 1.0, dt 0.05, 4.5 s, seeds 3 and 1;",
     "k1 (g_surround 4 in association / prefrontal / motor) on in every run but base. rate Hz / pairwise 50 ms r (per seed) / cells.",
     "Works = deep nuclei r <= 0.15 AND motor relay r <= 0.15 on both seeds, deep nuclei 20-30 Hz, relay 4-6 Hz, all in range.", ""]
works = []
for t in ORDER:
    if t not in R:
        continue
    runs = R[t]; seeds = sorted(runs); r0 = runs[seeds[0]]
    rng_ = all(runs[s]["_range_ok"] for s in seeds)
    L.append(f"== {t}: {r0['_cb_note']}; Purkinje inputs per deep cell {r0['_purkinje_per_deep']:.1f}; range "
             + ("OK" if rng_ else "OUT: " + "; ".join(", ".join(runs[s]["_out_of_range"]) for s in seeds if not runs[s]["_range_ok"])))
    for p in POPS:
        v = [runs[s][p] for s in seeds]
        L.append(f"   {p:<14}{sum(x['rate'] for x in v) / len(v):>7.2f} Hz  r " + " / ".join(f"{x['pair_r50']:.2f}" for x in v)
                 + f"   cells {v[0]['n']}")
    dn = [runs[s]["deep_nuclei"] for s in seeds]; mr = [runs[s]["motor_relay"] for s in seeds]
    ok = (t != "base" and rng_ and len(seeds) >= 2 and all(x["pair_r50"] <= 0.15 for x in dn + mr)
          and all(20 <= x["rate"] <= 30 for x in dn) and all(4 <= x["rate"] <= 6 for x in mr))
    L.append(f"   -> {'WORKS' if ok else 'does not work'}")
    if ok:
        works.append(t)
L.append(""); L.append("changes that work: " + (", ".join(works) if works else "none"))
open(os.path.join(O, "N13_cerebellum.txt"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
