"""Four architectures side by side: classical, PQC only, QKD only, QKD+PQC hybrid.

Every row says how it was obtained:  MEASURED (this machine), SIMULATED (key-reservation model), MODEL (arithmetic on measured
bytes with stated network assumptions), QUALITATIVE. Nothing here is a hospital-scale measurement.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CFG, load_json, save_json

pr, qk, sim, pq, ch = (load_json(f"{f}.json") for f in ("adaptive/protocol", "qkd/summary", "adaptive/simulation", "pqc/summary", "chain/summary"))
T = {(t["algorithm"], t["op"]): t["median_us"] for t in pq["timings"]}; est = pr["establishment"]; aes = pr["aes256gcm"]
MODES = ["classical", "pqc", "qkd", "hybrid", "fallback"]
FIBRE_MS_PER_KM, LINKS, REC = 4.9e-3, (2, 100), 200_000                     # 200 kB record


def retrieval_ms(m, km, mbps):
    """MODEL: 1.5 round trips for the three handshake messages, 1 for request/record, serialisation, measured CPU."""
    bytes_ = est[m]["wire_bytes"] + REC
    return 2.5 * 2 * km * FIBRE_MS_PER_KM + bytes_ * 8 / (mbps * 1e3) + (est[m]["median_us"] + aes[str(REC)]["encrypt"]["median_us"] + aes[str(REC)]["decrypt"]["median_us"]) / 1e3


fin = {r["L"]: r["rate"] * 1e9 for r in qk["finite"]["10000000"] if r["rate"]}
sigs = {"classical": ("ECDSA P-256", 71), "pqc": ("ML-DSA-65", 3309), "hybrid": ("ML-DSA-65", 3309), "fallback": ("ML-DSA-65", 3309)}
rows = {m: dict(
    establishment_cpu_us=est[m]["median_us"], establishment_sessions_per_s_one_core=1e6 / est[m]["median_us"], establishment_bytes=est[m]["wire_bytes"],
    consent_sign_us=T[(sigs[m][0], "sign")] if m in sigs else None, consent_verify_us=T[(sigs[m][0], "verify")] if m in sigs else None,
    consent_signature_bytes=sigs[m][1] if m in sigs else None, consent_signature_storage_gb_per_million=sigs[m][1] / 1e3 if m in sigs else None,
    retrieval_200kB_ms={f"{km} km, {b} Mbit/s": retrieval_ms(m, km, b) for km in (50, 100) for b in LINKS},
    qkd_bits_per_session=est[m]["qkd_bits_used"],
    max_sessions_per_s_at_km={L: fin.get(float(L), 0) / 256 for L in (25, 50, 100, 150, 200)} if est[m]["qkd_bits_used"] else None) for m in MODES}
q = CFG["adaptive"]; avail = q["mtbf_h"] / (q["mtbf_h"] + q["mttr_h"])
store_s = {f"{r} sessions/s": q["store_keys"] / r for r in (1, 20, 100)}
props = {   # QUALITATIVE; conditions are the usual assumptions of each primitive
    "classical": dict(recorded_traffic_vs_future_quantum_computer="exposed", if_ml_kem_broken="unaffected", if_qkd_link_down="unaffected", needs="PKI"),
    "pqc": dict(recorded_traffic_vs_future_quantum_computer="protected if ML-KEM holds", if_ml_kem_broken="exposed", if_qkd_link_down="unaffected", needs="PKI with ML-DSA"),
    "qkd": dict(recorded_traffic_vs_future_quantum_computer="protected if the devices behave as modelled and every relay is trusted", if_ml_kem_broken="unaffected", if_qkd_link_down="SERVICE STOPS when the key store is empty", needs="fibre, QKD devices, pre-shared keys per pair"),
    "hybrid": dict(recorded_traffic_vs_future_quantum_computer="protected if either ML-KEM or QKD holds", if_ml_kem_broken="protected only for sessions that received a QKD key", if_qkd_link_down="continues as ML-KEM + X25519", needs="all of the above")}
out = dict(kind="cpu/bytes MEASURED; retrieval MODEL; sessions per QKD supply SIMULATED; properties QUALITATIVE", record_bytes=REC, assumed_rtts=2.5, fibre_ms_per_km=FIBRE_MS_PER_KM,
           rows=rows, properties=props, qkd_only_availability=dict(kind="arithmetic from assumed MTBF/MTTR", link_availability=avail, full_store_lasts_s=store_s, outage_s=q["mttr_h"] * 3600),
           on_chain=dict(kind="MEASURED gas", grant=ch["gas_v2"]["grant consent"], anchor=ch["gas_v2"]["anchor record hash"], revoke=ch["gas_v2"]["revoke consent"],
                         note="Identical for all four architectures: the ledger's own transaction signature is secp256k1."))
save_json("architecture/comparison.json", out)
for m in MODES: print(m, {k: (round(v, 2) if isinstance(v, float) else v) for k, v in rows[m].items() if k != "retrieval_200kB_ms"}, {k: round(v, 1) for k, v in rows[m]["retrieval_200kB_ms"].items()})
print(avail, store_s)
