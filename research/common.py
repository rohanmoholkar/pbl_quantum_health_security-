"""Shared helpers: configuration, result files, environment record."""
import csv, datetime, hashlib, json, os, platform, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.environ.get("RESULTS_DIR") or os.path.join(ROOT, "results")   # verify.py redirects re-runs to a temporary copy
CONFIG_PATH = os.path.join(ROOT, "research", "config.json")
CFG = json.load(open(CONFIG_PATH))


def _run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception:
        return None


def environment():
    pk = {}
    for name in ("numpy", "scipy", "sklearn", "pandas", "xgboost", "shap", "matplotlib", "cryptography"):
        try:
            pk[name] = __import__(name).__version__
        except Exception:
            pk[name] = None
    return {
        "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "os": platform.platform(), "machine": platform.machine(),
        "cpu": _run(["sysctl", "-n", "machdep.cpu.brand_string"]) or platform.processor(),
        "logical_cpus": os.cpu_count(), "python": sys.version.split()[0], "packages": pk,
        "git_commit": _run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"]),
        "config_sha256": hashlib.sha256(open(CONFIG_PATH, "rb").read()).hexdigest(),
    }


def save_json(rel, obj, env=True):
    path = os.path.join(RESULTS, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if env:
        obj = {"_environment": environment(), **obj}
    with open(path, "w") as fh:
        json.dump(obj, fh, indent=2, default=float)
    return path


def load_json(rel):
    with open(os.path.join(RESULTS, rel)) as fh:
        return json.load(fh)


def save_csv(rel, rows):
    path = os.path.join(RESULTS, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return path


def sha256(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while b := fh.read(chunk):
            h.update(b)
    return h.hexdigest()
