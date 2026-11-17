"""Per-session readout of bench sessions (review 17 Nov 2026, 16:00): no action, ties (both action channels
> 5 Hz and within 5 Hz of each other), winner D1, the winner channel's GPi ratio (window / pre-cue; an action
needs < 0.6), rest D1 / D2, the action 1 / 2 split, premature actions, and rest on acted against no-action trials.

    python brain/analyze_replay.py brain/results/bench/psy_lat1.5_c0_s1.json [...]
"""
import json
import sys

import numpy as np


def row(path):
    r = json.load(open(path))
    pt = r.get("per_trial")
    if not pt:
        return f"{path}: no per-trial data (older session)"
    n = len(pt)
    none = [t for t in pt if t["action"] == 0]
    acted = [t for t in pt if t["action"] != 0]
    ties = sum(1 for t in pt if min(t["d1"]) > 5 and abs(t["d1"][0] - t["d1"][1]) < 5)
    win = np.mean([max(t["d1"]) for t in pt])
    gr = np.mean([t["gpi_ratio"][int(np.argmax(t["d1"]))] for t in pt])
    a1 = sum(1 for t in pt if t["action"] == 1)
    a2 = sum(1 for t in pt if t["action"] == 2)
    rest = lambda ts, k: np.mean([t[k] for t in ts]) if ts else float("nan")
    return (f"{path.split('/')[-1]:<34} n {n}  none {100 * len(none) / n:3.0f}%  ties {100 * ties / n:3.0f}%  "
            f"winner D1 {win:5.1f} Hz  winner GPi ratio {gr:.2f}  rest D1/D2 {r['rest_d1']:.2f}/{r['rest_d2']:.2f}  "
            f"action 1/2 {a1}/{a2}  premature {sum(r.get('premature', []))}  "
            f"rest D1/D2 acted {rest(acted, 'rest_d1'):.2f}/{rest(acted, 'rest_d2'):.2f} vs none "
            f"{rest(none, 'rest_d1'):.2f}/{rest(none, 'rest_d2'):.2f}")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        print(row(p))
