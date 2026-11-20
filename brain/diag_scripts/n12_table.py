"""N12 table: results/diag/N12_async.txt from N12_<knob>_seed<s>.json, means over the seeds, with the fixed reading."""
import glob, json, os
O = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "diag")
KN = {"base": "base", "k1": "k1 surround 4 in assoc / PFC / motor", "k2": "k2 basket -> pyramids x1.5", "k3": "k3 cortex -> cortex x0.5",
      "k4": "k4 thalamic loops x0.5", "k5": "k5 pyramid noise rate x2, w x0.5", "k6": "k6 L2/3 -> L2/3 x0.5"}
POPS = ["sensory_l23", "sensory_l5", "association_l23", "association_l5", "prefrontal_l23", "prefrontal_l5", "motor_l23", "motor_l5",
        "motor_relay", "md_relay", "deep_nuclei"]
R = {}
for p in glob.glob(os.path.join(O, "N12_*_seed*.json")):
    d = json.load(open(p)); R.setdefault(d["_knob"], {})[d["_seed"]] = d
L = ["N12 (review 20 Nov 2026, 10:00): one knob at a time, one-sided brain at rest, scale 1.0, dt 0.05, 4.5 s (0.5-4.5 s), seeds 3 and 1.",
     "Per population: rate (Hz) / pairwise 50 ms count correlation / absolute CV400 (and / counting); means over the seeds,",
     "pair r per seed in brackets. Works = pair r <= 0.10 on both seeds in motor L5, motor L2/3 AND motor relay, every population in range.", ""]
works = []
for k in KN:
    if k not in R:
        continue
    runs = R[k]; seeds = sorted(runs)
    rng_ = all(runs[s]["_range_ok"] for s in seeds)
    L.append(f"== {KN[k]} (seeds {seeds}); range " + ("OK" if rng_ else "OUT: " + "; ".join(f"seed {s}: " + ", ".join(runs[s]["_out_of_range"]) for s in seeds if not runs[s]["_range_ok"])))
    for p in POPS:
        v = [runs[s][p] for s in seeds]
        m = lambda q: sum(x[q] for x in v) / len(v)
        x400 = sum(x["cv400"] / x["cnt400"] for x in v) / len(v)
        L.append(f"   {p:<16}{m('rate'):>7.2f} Hz  r {m('pair_r50'):>6.3f} (" + " / ".join(f"{x['pair_r50']:.2f}" for x in v)
                 + f")  CV400 {m('cv400'):.3f} ({x400:.1f}x)")
    ok = rng_ and len(seeds) >= 2 and all(runs[s][p]["pair_r50"] <= 0.10 for s in seeds for p in ("motor_l5", "motor_l23", "motor_relay"))
    if ok:
        works.append(k)
    mot = sum(runs[s][p]["pair_r50"] for s in seeds for p in ("motor_l5", "motor_l23", "motor_relay")) / (3 * len(seeds))
    L.append(f"   -> mean motor-loop pair r {mot:.3f}; {'WORKS' if ok else 'does not work'}")
L.append(""); L.append("knobs that work: " + (", ".join(works) if works else "none"))
open(os.path.join(O, "N12_async.txt"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
