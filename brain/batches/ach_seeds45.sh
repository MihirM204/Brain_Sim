#!/usr/bin/env bash
# Acetylcholine powered, brain seeds 4 and 5 (review 19 Nov 2026, 18:10), side by side at 5 threads; then the verdict over 1-5.
set -uo pipefail
MAIN="$HOME/Documents/GitHub/brain-sim"; PY="$HOME/neuro-env/bin/python"; cd "$MAIN"; O=brain/results/diag
for sd in 4 5; do
  BRAIN_SCALE=1.0 BRAIN_DT=0.05 BRAIN_LIVE=0 caffeinate -i "$PY" brain/run_brain.py --test acetylcholine --powered --powered-seeds $sd --threads 5 --no-figure > $O/ach_powered_s$sd.out 2>&1 &
done; wait
# the verdict over every stored seed (1-5): recomputed from the store without running anything
"$PY" - <<'PY'
import json, numpy as np
k = {int(a): b for a, b in json.load(open("brain/results/brain_acetylcholine_powered_seeds.json")).items()}
rows = [dict(seed=s_, **v) for s_, v in sorted(k.items())]
m = {q: float(np.mean([r[q] for r in rows])) for q in rows[0] if q != "seed"}
lr = [np.log(r["theta_b"] / r["theta_a"]) for r in rows]
ok = all(r["level"] > 1.3 for r in rows) and m["theta_b"] / m["theta_a"] >= 1.3 and m["cx_b"] >= m["cx_a"]
txt = (f"acetylcholine (powered: seeds {tuple(r['seed'] for r in rows)}, 10 s, stimulus from 5 s): {'PASS' if ok else 'FAIL'}\n"
       f"  levels {', '.join(f'{r['level']:.2f}' for r in rows)}; mean CA1 theta ratio {m['theta_a']:.2f} -> {m['theta_b']:.2f} "
       f"(x{m['theta_b'] / m['theta_a']:.3f}, needs >= 1.3); mean cortex L2/3 {m['cx_a']:.2f} -> {m['cx_b']:.2f} Hz\n"
       f"  per seed: {', '.join(f'x{r['theta_b'] / r['theta_a']:.2f}' for r in rows)}; SE of the log ratio across seeds "
       f"{np.std(lr, ddof=1) / np.sqrt(len(lr)):.3f}\n")
open("brain/results/brain_acetylcholine_powered.txt", "w").write(txt)
print(txt)
PY
