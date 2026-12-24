"""Consistency and reproducibility checks for the paper.   python research/verify.py [names...]

  numbers      1. every number and table in the paper equals results/
  figures      2. every figure exists, is used (or listed as supplementary), and is byte-identical to a fresh drawing from results/
  references   3. every \\cite has an entry, every entry was confirmed in Crossref/DataCite/URL, none is unused
  names        4. standardised algorithm names and parameter sets, artefact sizes against FIPS 203/204/205, wording
  reruns       5. seeded experiments repeated in a temporary folder and compared value by value
  latex        6. both papers compile without undefined references or overfull lines
  data         7. SHA-256 of the raw datasets that are present

Checks run at the same time. Exit code 1 if any fails; a check that cannot run is reported as SKIP, never as PASS.
Timings (PQC, TLS, protocol) are hardware-dependent and are not re-measured here: see docs/RESULTS_VALIDATION.md.
"""
import csv, filecmp, glob, json, os, re, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import RESULTS, ROOT, load_json, sha256
from compare_runs import leaves

PAPER = f"{ROOT}/ieee_paper_latex"
SUPPLEMENTARY = {"qkd_channel"}      # generated and checked, but not shown in the paper
PAPERS = ("main", "short")          # full paper and 5-page version; both use the same generated numbers
CODE = "\n".join(re.sub(r"(?<!\\)%.*", "", open(f"{PAPER}/{p}.tex").read()) for p in PAPERS)
BIB = open(f"{PAPER}/references.bib").read()


def sh(cmd, env=None, cwd=ROOT):
    r = subprocess.run(cmd, cwd=cwd, env={**os.environ, **(env or {})}, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def numbers():
    rc, out = sh([sys.executable, "research/paper_numbers.py", "--check"])
    return rc == 0, out.strip()


def figures():
    used = set(re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", CODE))
    have = {os.path.basename(f)[:-4] for f in glob.glob(f"{PAPER}/figures/*.pdf")}
    with tempfile.TemporaryDirectory() as t:
        rc, out = sh([sys.executable, "research/figures.py"], {"FIGURES_DIR": t})
        stale = [f for f in (used | SUPPLEMENTARY) & have if not os.path.exists(f"{t}/{f}.pdf") or not filecmp.cmp(f"{t}/{f}.pdf", f"{PAPER}/figures/{f}.pdf", False)]
    bad = dict(missing=sorted(used - have), unused=sorted(have - used - SUPPLEMENTARY), stale=sorted(stale))
    return rc == 0 and not any(bad.values()), f"{len(used)} figures; " + (str(bad) if any(bad.values()) else "all current")


def references():
    cited = {k.strip() for g in re.findall(r"\\cite(?:\[[^\]]*\])?\{([^}]+)\}", CODE) for k in g.split(",")}
    keys = re.findall(r"^@\w+\{([^,\s]+),", BIB, re.M); log = {r["key"]: r["status"] for r in load_json("references.json")["entries"]}
    bad = dict(undefined=sorted(cited - set(keys)), duplicate=sorted({k for k in keys if keys.count(k) > 1}), uncited=sorted(set(keys) - cited),
               unconfirmed=sorted(k for k in keys if log.get(k) not in ("OK", "URL OK")))
    return not (bad["undefined"] or bad["duplicate"] or bad["unconfirmed"]), f"{len(cited)} cited, {len(keys)} entries; " + str({k: v for k, v in bad.items() if v} or "all confirmed")


FIPS = {"ML-KEM-512": (1, dict(public_key=800, private_key=1632, ciphertext=768)), "ML-KEM-768": (3, dict(public_key=1184, private_key=2400, ciphertext=1088)),
        "ML-KEM-1024": (5, dict(public_key=1568, private_key=3168, ciphertext=1568)), "ML-DSA-44": (2, dict(public_key=1312, private_key=2560, signature=2420)),
        "ML-DSA-65": (3, dict(public_key=1952, private_key=4032, signature=3309)), "ML-DSA-87": (5, dict(public_key=2592, private_key=4896, signature=4627)),
        "SLH-DSA-SHA2-128s": (1, dict(public_key=32, private_key=64, signature=7856)), "SLH-DSA-SHA2-128f": (1, dict(public_key=32, private_key=64, signature=17088)),
        "SLH-DSA-SHA2-256s": (5, dict(public_key=64, private_key=128, signature=29792))}


def names():
    text = CODE + "".join(open(f).read() for f in glob.glob(f"{PAPER}/generated/tab_*.tex")); bad = []
    bad += [m for m in re.findall(r"\b(?:CRYSTALS|Kyber|Dilithium|SPHINCS\+?|FALCON)\w*", text, re.I)]
    bad += [f"ML-KEM-{x}" for x in re.findall(r"ML-KEM-(\d+)", text) if x not in ("512", "768", "1024")]
    bad += [f"ML-DSA-{x}" for x in re.findall(r"ML-DSA-(\d+)", text) if x not in ("44", "65", "87")]
    bad += [f"SLH-DSA-{x}" for x in re.findall(r"SLH-DSA-(?:SHA2-|SHAKE-)?(\d+\w*)", text) if x not in ("128s", "128f", "192s", "192f", "256s", "256f")]
    bad += re.findall(r"unbreakable|guaranteed security|zero fraud|completely quantum-proof|perfect protection|100\\?% secure|military-grade", text, re.I)
    d = load_json("pqc/summary.json"); checked = 0
    for a, (cat, want) in FIPS.items():
        for k, v in want.items():
            checked += 1
            if d["sizes"][a].get(k) != v: bad.append(f"{a} {k}: measured {d['sizes'][a].get(k)}, FIPS {v}")
        if d["fips_check"][a]["category"] != cat: bad.append(f"{a}: category {d['fips_check'][a]['category']}, FIPS {cat}")
    return not bad, f"{checked} sizes and {len(FIPS)} categories compared with FIPS 203-205; " + (f"problems: {bad}" if bad else "names and wording OK")


TIMED = ("measured_hashes_per_s_one_core", "days_one_core")     # a timing inside a seeded result: reported, not required to repeat


def differ(a, b):
    A, B = ({x: v for x, v in leaves(json.load(open(f))) if not x.endswith(TIMED)} for f in (a, b)); k = A.keys() & B.keys()
    w = max((abs(A[x] - B[x]) / max(abs(A[x]), abs(B[x]), 1e-12) for x in k if A[x] == A[x] and B[x] == B[x]), default=0.)
    return len(k), w, A.keys() == B.keys()


def reruns():
    chain = f"{ROOT}/.venv-chain/bin/python"; msgs, good = [], True
    with tempfile.TemporaryDirectory() as t:
        shutil.copytree(RESULTS, f"{t}/r", ignore=shutil.ignore_patterns("logs", "parts")); env = {"RESULTS_DIR": f"{t}/r", "IDS_JOBS": "3"}
        jobs = {"qkd/summary.json": [sys.executable, "research/qkd/run_qkd.py"], "adaptive/simulation.json": [sys.executable, "research/adaptive/simulate.py"]}
        if os.path.exists(chain): jobs["chain/summary.json"] = [chain, "research/chain/run_chain.py"]
        else: msgs.append("SKIP contracts (.venv-chain missing)")
        if os.path.exists(f"{ROOT}/datasets/cache/improved.parquet"): jobs["ids/runs_impr_time.csv"] = [sys.executable, "research/ids/evaluate.py", "impr_time", "1"]
        else: msgs.append("SKIP intrusion detection (run `make data`)")
        with ThreadPoolExecutor(4) as ex: res = dict(zip(jobs, ex.map(lambda c: sh(c, env), jobs.values())))
        for f, (rc, out) in res.items():
            if rc: good = False; msgs.append(f"{f}: FAILED {out[-300:]}"); continue
            if f.endswith(".json"):
                n, w, same = differ(f"{RESULTS}/{f}", f"{t}/r/{f}"); good &= w < 1e-6 and same
            else:
                new = {(r["model"], r["seed"]): r for r in csv.DictReader(open(f"{t}/r/{f}"))}; old = {(r["model"], r["seed"]): r for r in csv.DictReader(open(f"{RESULTS}/{f}"))}
                pairs = [(float(v), float(old[k][c])) for k, r in new.items() for c, v in r.items() if c not in ("model", "seed", "fit_seconds") and v and old[k][c]]
                n, w = len(pairs), max(abs(x - y) / max(abs(x), abs(y), 1e-12) for x, y in pairs); good &= w < 1e-6 and n > 0
            msgs.append(f"{f}: {n} values, max relative difference {w:.0e}")
            if f.startswith("chain"):
                h = [json.load(open(f"{d}/{f}"))["abha_enumeration"]["measured_hashes_per_s_one_core"] / 1e6 for d in (RESULTS, f"{t}/r")]
                msgs.append(f"  timing, not compared: SHA-256 rate {h[0]:.1f} M/s stored, {h[1]:.1f} M/s now (under load)")
    rc, out = sh([sys.executable, "-c", "import sys; sys.path[:0]=['research/adaptive','research']; import protocol as p; r=p.self_test(); print(sum(r.values()),'of',len(r),'protocol tests pass'); sys.exit(not all(r.values()))"])
    good &= rc == 0; msgs.append(out.strip().splitlines()[-1])
    return good, "\n               ".join(msgs)


def latex():
    if not shutil.which("tectonic"): return None, "tectonic not installed"
    with ThreadPoolExecutor(2) as ex: r = dict(zip(PAPERS, ex.map(compile_paper, PAPERS)))
    return all(ok for ok, _ in r.values()), "; ".join(f"{p}: {m}" for p, (_, m) in r.items())


def compile_paper(name):
    with tempfile.TemporaryDirectory() as t:
        rc, out = sh(["tectonic", "-X", "compile", f"{name}.tex", "--outdir", t, "--keep-logs"], cwd=PAPER)
        log = open(f"{t}/{name}.log", errors="replace").read() if os.path.exists(f"{t}/{name}.log") else out
    bad = sorted(set(re.findall(r"(?:Citation|Reference) `[^']+' .*undefined|^! .*|Overfull \\hbox \((?:[2-9]|\d\d+)\.\d+pt[^\n]*", log, re.M)))
    pages = re.search(r"\((\d+) pages?", log)
    return rc == 0 and not bad, f"{pages.group(1) if pages else '?'} pages; " + (str(bad[:5]) if bad else "no undefined references, no overfull lines")


def data():
    want = {"CICIDS2017_improved.zip": "data_improved", "ciciomt2024_v13.zip": "data_iomt"}; ok, n = True, 0
    with ThreadPoolExecutor(2) as ex:
        have = {f: ex.submit(sha256, f"{ROOT}/datasets/raw/{f}") for f in want if os.path.exists(f"{ROOT}/datasets/raw/{f}")}
        for f, h in have.items(): ok &= h.result() == load_json(f"ids/{want[f]}.json")["sha256"]; n += 1
    for f, h in load_json("ids/data_original.json")["sha256"].items():
        p = f"{ROOT}/datasets/cicids2017/machine_learning/{f}"; ok &= os.path.exists(p) and sha256(p) == h; n += 1
    return ok, f"{n} files checked" + ("" if len(have) == 2 else f"; not downloaded: {sorted(set(want) - set(have))}")


if __name__ == "__main__":
    ALL = dict(numbers=numbers, figures=figures, references=references, names=names, reruns=reruns, latex=latex, data=data)
    pick = sys.argv[1:] or list(ALL); t0 = time.time(); failed = False
    with ThreadPoolExecutor(len(pick)) as ex:
        fut = {k: ex.submit(ALL[k]) for k in pick}
        for k, f in fut.items():
            try: ok, msg = f.result()
            except Exception as e: ok, msg = False, f"{type(e).__name__}: {e}"
            failed |= ok is False; print(f"{'SKIP' if ok is None else 'PASS' if ok else 'FAIL'}  {k:<11}{msg}", flush=True)
    print(f"{time.time() - t0:.0f} s"); sys.exit(failed)
