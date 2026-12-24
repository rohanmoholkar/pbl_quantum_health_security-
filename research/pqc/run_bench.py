"""Build and run bench.c, summarise, and check artefact sizes against FIPS 203/204/205.

Five independent processes run one after another. The reported value is the median of the five process medians, with their
minimum and maximum. A bootstrap interval inside one process is NOT reported: two early runs (results/pqc/earlier_runs/) differed
by a factor of two while each had a narrow interval, because the scheduler had chosen different core types.
A consistency check compares the sum of the primitives of a classical handshake with the separately measured protocol.
Run on an otherwise idle machine; results describe this machine and library build only.
"""
import os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CFG, ROOT, load_json, save_csv, save_json

# Normative sizes in bytes: (public/encapsulation key, private/decapsulation key, ciphertext or signature)
# FIPS 203 Table 3, FIPS 204 Table 2, FIPS 205 Table 2 (private key 4n, public key 2n); checked against the documents' text.
FIPS = {
    "ML-KEM-512": (800, 1632, 768, 1, "FIPS 203"), "ML-KEM-768": (1184, 2400, 1088, 3, "FIPS 203"),
    "ML-KEM-1024": (1568, 3168, 1568, 5, "FIPS 203"),
    "ML-DSA-44": (1312, 2560, 2420, 2, "FIPS 204"), "ML-DSA-65": (1952, 4032, 3309, 3, "FIPS 204"),
    "ML-DSA-87": (2592, 4896, 4627, 5, "FIPS 204"),
    "SLH-DSA-SHA2-128s": (32, 64, 7856, 1, "FIPS 205"), "SLH-DSA-SHA2-128f": (32, 64, 17088, 1, "FIPS 205"),
    "SLH-DSA-SHA2-256s": (64, 128, 29792, 5, "FIPS 205"),
}


def main():
    c = CFG["pqc"]
    here = f"{ROOT}/research/pqc"
    prefix = os.environ.get("OPENSSL_PREFIX") or subprocess.run(
        ["brew", "--prefix", "openssl"], capture_output=True, text=True).stdout.strip()
    subprocess.run(["cc", "-O2", "-o", f"{here}/bench", f"{here}/bench.c", f"-I{prefix}/include",
                    f"-L{prefix}/lib", "-lcrypto"], check=True)
    load0 = os.getloadavg()[0]
    raw, t, sizes, mem, ver = [], {}, {}, {}, None
    for proc in range(c["processes"]):
        out = subprocess.run([f"{here}/bench", str(c["min_batch_seconds"]), str(c["batches"]), str(c["warmup_seconds"]),
                              str(c["message_bytes"])], capture_output=True, text=True, check=True).stdout
        for r in (l.split(",") for l in out.splitlines()):
            if r[0] == "V": ver = r[1]
            if r[0] == "T": t.setdefault((r[1], r[2], r[3]), {}).setdefault(proc, []).append(float(r[6]) / 1e3); raw.append([proc] + r)
            if r[0] == "S": sizes.setdefault(r[2], {})[r[3]] = int(r[4])
            if r[0] == "M": mem[(r[2], r[3])] = int(r[4])
    rows = []
    for (cls, alg, op), v in t.items():
        med = [float(np.median(x)) for x in v.values()]
        rows.append(dict(cls=cls, algorithm=alg, op=op, processes=len(med), batches=sum(map(len, v.values())), median_us=float(np.median(med)),
                         min_process_median_us=min(med), max_process_median_us=max(med), peak_heap_bytes=mem[(alg, op)]))
    us = {(r["algorithm"], r["op"]): r["median_us"] for r in rows}
    x, e = "X25519 (DHKEM)", "ECDSA P-256"
    primitives = 2 * us[(x, "keygen")] + 2 * us[(x, "decaps")] + 2 * us[(e, "sign")] + 2 * us[(e, "verify")]
    proto = load_json("adaptive/protocol.json")["establishment"]["classical"]["median_us"]
    consistency = dict(sum_of_primitives_us=primitives, protocol_measured_us=proto, ratio=primitives / proto, ok=0.6 < primitives / proto < 1.15,
                       note="classical handshake: 2 X25519 key generations, 2 exchanges, 2 ECDSA signatures, 2 verifications; DHKEM decapsulation includes a KDF")
    checks = {}
    for a, (pk, sk, x, cat, std) in FIPS.items():
        s = sizes[a]
        checks[a] = dict(standard=std, category=cat, public_key=pk, private_key=sk, ciphertext_or_signature=x,
                         library_matches=(s.get("public_key"), s.get("private_key"),
                                          s.get("ciphertext", s.get("signature"))) == (pk, sk, x))
    save_csv("pqc/timings.csv", rows)
    save_csv("pqc/raw_samples.csv", [dict(process=r[0], cls=r[2], algorithm=r[3], op=r[4], batch=r[5], ops=r[6], ns_per_op=r[7])
                                     for r in raw])
    save_json("pqc/summary.json", dict(library=ver, load_average_at_start=load0, settings=c, consistency_with_protocol=consistency, timings=rows, sizes=sizes, fips_check=checks))
    print(ver, "load", load0)
    for r in rows:
        print(f"{r['cls']} {r['algorithm']:<26}{r['op']:<8}{r['median_us']:>12.2f} us  [{r['min_process_median_us']:.2f}, {r['max_process_median_us']:.2f}] heap {r['peak_heap_bytes']}")
    print("consistency", consistency); assert consistency["ok"], "primitive and protocol timings disagree: machine state changed"
    bad = [a for a, k in checks.items() if not k["library_matches"]]
    print("FIPS size check:", "OK" if not bad else f"MISMATCH {bad}")


if __name__ == "__main__":
    main()
