"""Read-out distance (review 19 Nov 2026, 05:45): per trial, the log of (winner / other motor L5 half), where the winner
is the striatal winner's channel (D1 a vs b; channel 0 -> half 0, channel 2 -> half 1). Reports the geometric mean ratio,
the SD of the log, the distance of the mean to the read-out threshold (RESP_RATIO 1.15) in SDs, the fraction of trials
under 1.15, relay and motor medians (winner / other), and, for probe logs, premature actions, rest rates and the
populations out of range. Works on probe_decision logs and run_task logs (their trial lines).
Aim: distance >= 2.2 SDs (under 1.5% of trials below 1.15 by chance), premature 0, rest in range.

    python3 brain/diag_scripts/readout_dprime.py LOG [LOG ...]
"""
import math
import re
import statistics as st
import sys

THR = 1.15


def trials(text):
    out = []
    for ln in text.replace("\r", "\n").split("\n"):
        if not (re.match(r"^\s+[AB]: action", ln) or re.match(r"^\s+trial +\d+ ", ln)):
            continue
        d1 = re.search(r"D1 +(\d+)/ *(\d+)", ln)
        rel = re.search(r"relay ([\d.]+)/([\d.]+)", ln)
        mot = re.search(r"motor ([\d.]+)/([\d.]+)", ln)
        if not (d1 and rel and mot):
            continue
        a, b = map(float, d1.groups())
        w = 0 if a >= b else 1
        r, m = list(map(float, rel.groups())), list(map(float, mot.groups()))
        out.append(dict(w=w, rel=(r[w], r[1 - w]), mot=(m[w], m[1 - w]), none="no action" in ln or " -  D1" in ln))
    return out


def report(path):
    text = open(path).read()
    ts = trials(text)
    if not ts:
        return f"{path}: no trial lines"
    lr = [math.log(max(t["mot"][0], 1e-3) / max(t["mot"][1], 1e-3)) for t in ts]
    mu, sd = st.mean(lr), (st.stdev(lr) if len(lr) > 1 else float("nan"))
    dist = (mu - math.log(THR)) / sd if sd and sd == sd else float("nan")
    under = sum(1 for x in lr if x < math.log(THR)) / len(lr)
    med = lambda k, j: st.median(t[k][j] for t in ts)
    line = (f"{path.split('/')[-1]}: n {len(ts)}; geometric mean ratio {math.exp(mu):.2f}, SD of log {sd:.2f}, "
            f"distance to {THR} {dist:.2f} SD, under {THR}: {100 * under:.0f}% (no action {sum(t['none'] for t in ts)}); "
            f"relay winner / other median {med('rel', 0):.1f} / {med('rel', 1):.1f}; motor {med('mot', 0):.1f} / {med('mot', 1):.1f}")
    pm = re.search(r"premature (\d+) (\d+)", text)
    if pm:
        line += f"; premature {pm.group(2)}"
    rest = re.search(r"rest \(300 ms before each stimulus\): (motor L5.*Hz)", text)
    if rest:
        line += f"; rest {rest.group(1)}"
    oor = re.search(r"populations out of range: (.*)", text)
    if oor:
        line += f"; out of range: {oor.group(1).strip()}"
    return line


if __name__ == "__main__":
    for p in sys.argv[1:]:
        print(report(p))
