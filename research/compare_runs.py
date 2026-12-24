"""Compare two copies of results/ number by number.   python research/compare_runs.py <old_results_dir> [new_results_dir]

Reports, per file, the largest relative difference of any numeric leaf. Timings vary between runs (fit_seconds is skipped); everything seeded should be identical.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import RESULTS


def leaves(o, p=""):
    if isinstance(o, dict):
        for k, v in o.items():
            if k not in ("_environment", "fit_seconds"): yield from leaves(v, f"{p}/{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from leaves(v, f"{p}[{i}]")
    elif isinstance(o, (int, float)) and not isinstance(o, bool): yield p, float(o)


if __name__ == "__main__":
    old, new = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else RESULTS
    for d, _, fs in sorted(os.walk(old)):
        for f in sorted(fs):
            a = os.path.join(d, f); b = os.path.join(new, os.path.relpath(a, old))
            if not f.endswith(".json") or f.startswith("_") or not os.path.exists(b): continue
            A, B = dict(leaves(json.load(open(a)))), dict(leaves(json.load(open(b)))); k = A.keys() & B.keys()
            w = max(((abs(A[x] - B[x]) / max(abs(A[x]), abs(B[x]), 1e-12), x) for x in k if A[x] == A[x] and B[x] == B[x]), default=(0, ""))
            print(f"{os.path.relpath(a, old):<34} {len(k):>6} values  {'identical' if w[0] == 0 else f'max rel. diff {w[0]:.2e} at {w[1]}'}{'' if len(k) == len(A) == len(B) else f'   (old {len(A)}, new {len(B)})'}")
