"""N1 driver (review 18 Nov 2026, 22:10): bisect the model commits between a good and a bad commit for the
acetylcholine test first, then for sleep, reusing the points already run (bisect_point.sh runs both tests per point
and logs one line to brain/results/diag/N1_bisect.txt). Stops at the first bad commit for each test, or at --deadline.

    python3 brain/diag_scripts/bisect_driver.py --good 38c62c0 --bad HEAD --deadline 02:30
"""
import argparse
import datetime
import os
import re
import subprocess

MAIN = os.path.expanduser("~/Documents/GitHub/brain-sim")
LOG = os.path.join(MAIN, "brain/results/diag/N1_bisect.txt")
PATHS = ["brain/regions", "brain/cells", "brain/mod", "brain/connectome.py", "brain/assembly.py", "brain/plasticity.py",
         "brain/world.py", "brain/config.json", "brain/neuromodulators.py"]


def sh(*a):
    return subprocess.run(a, cwd=MAIN, capture_output=True, text=True, check=True).stdout.strip()


def verdicts():
    """{short commit: {'acetylcholine': bool, 'sleep': bool}} from the log lines."""
    out = {}
    for ln in open(LOG):
        c = ln.split()[0]
        ok_a = "[OK ] acetylcholine" in ln
        ok_s = "[OK ] sleep" in ln
        if "ACh:" in ln:
            out[c] = {"acetylcholine": ok_a, "sleep": ok_s}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--good", required=True)
    ap.add_argument("--bad", default="HEAD")
    ap.add_argument("--deadline", default="02:30")
    a = ap.parse_args()
    good = sh("git", "rev-parse", "--short=7", a.good)
    bad = sh("git", "rev-parse", "--short=7", a.bad)
    commits = sh("git", "log", "--reverse", "--format=%h", "--abbrev=7", f"{good}..{bad}", "--", *PATHS).split()
    seq = [good] + commits                     # seq[0] good; seq[-1] = bad (HEAD's last model commit)
    hh, mm = map(int, a.deadline.split(":"))
    now = datetime.datetime.now()
    deadline = now.replace(hour=hh, minute=mm, second=0)
    if deadline < now:
        deadline += datetime.timedelta(days=1)
    print(f"{len(commits)} model commits after {good}; last = {seq[-1]} (known bad at dt 0.05: run_brain on main, 18 Nov)")
    known_bad = {seq[-1]}
    for test in ("acetylcholine", "sleep"):
        lo, hi = 0, len(seq) - 1             # seq[lo] passes, seq[hi] fails
        while hi - lo > 1:
            if datetime.datetime.now() > deadline:
                print(f"{test}: deadline reached; interval left {seq[lo]} (good) .. {seq[hi]} (bad)")
                break
            mid = (lo + hi) // 2
            v = verdicts().get(seq[mid])
            if v is None:
                subprocess.run([os.path.join(MAIN, "brain/diag_scripts/bisect_point.sh"), seq[mid]], check=False)
                v = verdicts().get(seq[mid])
            if v is None:
                print(f"{test}: no result at {seq[mid]}; stopping")
                break
            if v[test]:
                lo = mid
            else:
                hi = mid
        else:
            sub = sh("git", "log", "-1", "--format=%h %cd %s", "--date=format:%d %b %H:%M", seq[hi])
            print(f"{test}: first bad commit {sub} (last good {seq[lo]})")
            with open(LOG, "a") as f:
                f.write(f"RESULT {test}: first bad commit {sub}; last good {seq[lo]}\n")
            continue
        with open(LOG, "a") as f:
            f.write(f"RESULT {test}: not finished; interval {seq[lo]} (good) .. {seq[hi]} (bad)\n")


if __name__ == "__main__":
    main()
