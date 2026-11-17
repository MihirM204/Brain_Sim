"""
Run manifest and guard (PLAN, "Failure mitigation", 17 Nov 2026).

Every long run prints and logs a manifest (commit, scale, seed, threads, every option, the absolute output
paths) and refuses to start when:
- the working tree has uncommitted changes to model files (brain/regions/, brain/cells/, brain/mod/,
  connectome.py, assembly.py, plasticity.py, world.py, config.json): the result could not be reproduced;
- an output path is not writable;
- the scale in force differs from the one asked for.
`--allow-dirty` overrides the first (for smoke tests while developing); say so in the log.

    from brain import runguard
    runguard.check(args, outputs=[path1, path2], allow_dirty=args.allow_dirty)
"""
import datetime
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MODEL_PATHS = ["brain/regions", "brain/cells", "brain/mod", "brain/connectome.py", "brain/assembly.py",
               "brain/plasticity.py", "brain/world.py", "brain/config.json"]


def _git(*args):
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception as e:          # never let the guard itself crash a run on a git problem
        return f"(git failed: {e})"


def manifest(args, outputs=()):
    from brain.regions.base import CONFIG
    return {
        "time": datetime.datetime.now().isoformat(timespec="seconds"),
        "commit": _git("rev-parse", "--short", "HEAD"),
        "dirty_model_files": [x for x in _git("status", "--porcelain", "--", *MODEL_PATHS).splitlines() if x],
        "scale": CONFIG.get("scale"),
        "argv": sys.argv,
        "options": {k: v for k, v in sorted(vars(args).items())},
        "outputs": [os.path.abspath(o) for o in outputs],
        "host_cores": os.cpu_count(),
    }


def check(args, outputs=(), allow_dirty=False, log_path=None):
    """Print the manifest (and append it to log_path), then refuse on a guard failure (SystemExit)."""
    m = manifest(args, outputs)
    text = "manifest: " + json.dumps(m, default=str)
    print(text, flush=True)
    if log_path:
        os.makedirs(os.path.dirname(os.path.abspath(log_path)), exist_ok=True)
        with open(log_path, "a") as f:
            f.write(text + "\n")
    problems = []
    if m["dirty_model_files"] and not allow_dirty:
        problems.append("uncommitted changes to model files: " + "; ".join(m["dirty_model_files"])
                        + " (commit first, or --allow-dirty for a smoke test)")
    for o in m["outputs"]:
        d = os.path.dirname(o) or "."
        try:
            os.makedirs(d, exist_ok=True)
        except OSError:
            pass
        if not os.access(d, os.W_OK):
            problems.append(f"output directory not writable: {d}")
    want = getattr(args, "scale", None)
    if want is not None and abs(float(m["scale"]) - float(want)) > 1e-9:
        problems.append(f"scale in force {m['scale']} differs from the one asked for {want}")
    if problems:
        raise SystemExit("run guard refused to start:\n  - " + "\n  - ".join(problems))
    return m
