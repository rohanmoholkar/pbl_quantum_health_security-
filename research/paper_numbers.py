"""Write every number and data table of the paper from results/.   python research/paper_numbers.py [--check]

ieee_paper_latex/generated/numbers.tex  defines \\val{key}; an unknown key stops the LaTeX build.
ieee_paper_latex/generated/tab_*.tex    table bodies.
--check regenerates in memory and fails if a committed file differs, i.e. if paper and results disagree.
"""
import csv, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CFG, RESULTS, ROOT, load_json

OUT = f"{ROOT}/ieee_paper_latex/generated"
V, TAB = {}, {}
J = {k: load_json(f"{v}.json") for k, v in dict(q="qkd/summary", p="pqc/summary", pr="adaptive/protocol", s="adaptive/simulation", t="adaptive/tls", c="chain/summary", a="architecture/comparison",
     adv="ids/adversarial", ctl="ids/adversarial_control", ui="ids/unseen_impr_time", um="ids/unseen_iomt_time", si="ids/shap_impr_time", sm="ids/shap_iomt_time", op="ids/operational", lr="legacy/rf", lm="legacy/mlp",
     do="ids/data_original", di="ids/data_improved", dm="ids/data_iomt").items()}
EV = {p: load_json(f"ids/eval_{p}.json") for p in ("orig_random", "orig_dedup", "impr_random", "impr_time", "iomt_random", "iomt_time")}


def n(x, d=0): return f"{x:,.{d}f}".replace(",", "{,}")
def sig(x, k=3):
    if x == 0: return "0"
    d = max(0, k - 1 - int(np.floor(np.log10(abs(x))))); return n(round(x, d if d else -int(np.floor(np.log10(abs(x))) - k + 1)), d)
def pc(x, d=1): return f"{100 * x:.{d}f}"
def pm(s, d=4): return f"{s['mean']:.{d}f}" + (f"$\\pm${s['ci95']:.{d}f}" if s.get("ci95") is not None else "")
def row(*c): return " & ".join(map(str, c)) + r" \\"
def rate(b): return "0" if not b else (f"{b / 1e6:.2f}\\,M" if b >= 1e6 else f"{b / 1e3:.1f}\\,k" if b >= 1e3 else f"{b:.0f}")


# ---------------------------------------------------------------- QKD
q = J["q"]; cur = {r["L"]: r for r in q["curve"]}; fin = {k: {r["L"]: r for r in v} for k, v in q["finite"].items()}
V["qkd.val.pub"], V["qkd.val.ours"] = f"{q['validation'][0]['published_km']:.2f}", f"{q['validation'][0]['ours_km']:.2f}"
V["qkd.val2.pub"], V["qkd.val2.ours"] = f"{q['validation'][1]['published_km']:.2f}", f"{q['validation'][1]['ours_km']:.2f}"
for k, v in q["cutoffs_km"].items(): V[f"qkd.cut.{k}"] = f"{v:.0f}"
for p in ("p5", "p50", "p95"): V[f"qkd.mc.{p}"] = f"{q['uncertainty']['cutoff_km'][p]:.0f}"
for par, d in q["sweeps"].items():
    for v, s in d.items(): V[f"qkd.sweep.{par}.{v}"] = f"{s['cutoff_km']:.0f}"
V["qkd.const.120"] = f"{q['legacy_at_120km_bps'] / 1e3:.0f}"
for t in ("1e-06", "1e-05"): V[f"qkd.dead.{t}"] = f"{q['dead_time_bps'][t]['10'] / 1e3:.0f}"
V["qkd.dead.0"] = f"{q['dead_time_bps']['0.0']['10'] / 1e6:.2f}"
R = []
for L in (10., 25., 50., 75., 100., 125., 150.):
    c = cur[L]; f = lambda k: (fin[k].get(L) or {}).get("rate") or 0
    R.append(row(f"{L:.0f}", f"{100 * c['qber_signal']:.2f}", rate(c["decoy_asym_bps"]), rate(f("100000") * 1e9), rate(f("10000000") * 1e9), rate(f("1000000000") * 1e9), n((fin["10000000"].get(L) or {}).get("block_seconds") or 0) if f("10000000") else "--", n(f("10000000") * 1e9 / 256, 0 if f("10000000") * 1e9 / 256 > 10 else 1)))
    V[f"qkd.fin7.{L:.0f}"] = rate(f("10000000") * 1e9); V[f"qkd.fin5.{L:.0f}"] = rate(f("100000") * 1e9); V[f"qkd.asym.{L:.0f}"] = rate(c["decoy_asym_bps"])
TAB["qkd"] = R; V["qkd.keys.100"] = f"{(fin['10000000'][100.]['rate'] * 1e9) / 256:.0f}"
# ---------------------------------------------------------------- PQC
T = pd.DataFrame(J["p"]["timings"]); sz, fc = J["p"]["sizes"], J["p"]["fips_check"]
us = lambda a, o: float(T[(T.algorithm == a) & (T.op == o)].median_us.iloc[0])
cat = lambda a: str(fc[a]["category"]) if a in fc else {"X25519MLKEM768 (hybrid)": "3"}.get(a, "none")
for cls, ops, name in (("KEM", ("keygen", "encaps", "decaps"), "kem"), ("SIG", ("keygen", "sign", "verify"), "sig")):
    R = []
    for a in dict.fromkeys(T[T.cls == cls].algorithm):
        s = sz[a]; pk = s.get("public_key", {"RSA-2048 (RSASVE)": 256, "RSA-3072 (RSASVE)": 384, "RSA-2048 (PSS)": 256, "RSA-3072 (PSS)": 384, "X25519MLKEM768 (hybrid)": 1216}.get(a))
        R.append(row(a.replace(" (hybrid)", "").replace("SLH-DSA-SHA2-", "SLH-DSA-"), cat(a), *[sig(us(a, o)) for o in ops], n(pk), n(s.get("ciphertext") or s.get("signature"))))
        for o in ops: V[f"pqc.{a}.{o}"] = sig(us(a, o))
    TAB[name] = R
V["pqc.kg.ratio"] = n(round(us("RSA-2048 (RSASVE)", "keygen") / us("ML-KEM-512", "keygen"), -1))
V["pqc.sess.x25519"], V["pqc.sess.mlkem768"] = (n(sum(us(a, o) for o in ("keygen", "encaps", "decaps")), 0) for a in ("X25519 (DHKEM)", "ML-KEM-768"))
V["pqc.slh.sign.ms"] = f"{us('SLH-DSA-SHA2-128s', 'sign') / 1e3:.0f}"; V["pqc.consistency"] = f"{J['p']['consistency_with_protocol']['ratio']:.2f}"; V["pqc.lib"] = " ".join(J["p"]["library"].split()[:2])
# ---------------------------------------------------------------- protocol, architectures, TLS
E = J["pr"]["establishment"]; A = J["a"]["rows"]
for m in E: V[f"proto.{m}.us"], V[f"proto.{m}.b"] = n(E[m]["median_us"], 0 if E[m]["median_us"] > 20 else 1), n(E[m]["wire_bytes"])
V["proto.extra.us"], V["proto.extra.b"] = f"{E['hybrid']['median_us'] - E['pqc']['median_us']:.0f}", str(E['hybrid']['wire_bytes'] - E['pqc']['wire_bytes'])
for s, v in J["pr"]["aes256gcm"].items(): V[f"aes.{s}"] = sig(v["encrypt"]["median_us"], 2)
M = ["classical", "pqc", "qkd", "hybrid", "fallback"]; cell = lambda f: [f(A[m]) for m in M]
TAB["arch"] = [row("Establishment CPU ($\\mu$s)", "M", *cell(lambda r: n(r["establishment_cpu_us"], 0 if r["establishment_cpu_us"] > 20 else 1))),
    row("Establishment traffic (B)", "M", *cell(lambda r: n(r["establishment_bytes"]))),
    row("Sessions/s, one core", "M", *cell(lambda r: n(round(r["establishment_sessions_per_s_one_core"], -1)))),
    row("Consent sign / verify ($\\mu$s)", "M", *cell(lambda r: f"{r['consent_sign_us']:.0f} / {r['consent_verify_us']:.0f}" if r["consent_sign_us"] else "--")),
    row("Consent signature (B)", "M", *cell(lambda r: n(r["consent_signature_bytes"]) if r["consent_signature_bytes"] else "--")),
    row("Fetch 200\\,kB, 50\\,km, 100\\,Mbit/s (ms)", "A", *cell(lambda r: f"{r['retrieval_200kB_ms']['50 km, 100 Mbit/s']:.1f}")),
    row("Fetch 200\\,kB, 50\\,km, 2\\,Mbit/s (ms)", "A", *cell(lambda r: f"{r['retrieval_200kB_ms']['50 km, 2 Mbit/s']:.0f}")),
    row("QKD key per session (bit)", "--", *cell(lambda r: r["qkd_bits_per_session"])),
    row("Max.\\ keyed sessions/s, 50 / 100 / 150\\,km", "S", *cell(lambda r: " / ".join(n(r["max_sessions_per_s_at_km"][k], 0 if r["max_sessions_per_s_at_km"][k] > 10 else 1) for k in ("50", "100", "150")) if r["max_sessions_per_s_at_km"] else "--"))]
V["arch.avail"] = pc(J["a"]["qkd_only_availability"]["link_availability"])
V["tls.slow.ratio"] = f"{J['t']['rows'][4]['model_ms']['50 km, 2 Mbit/s'] / J['t']['rows'][0]['model_ms']['50 km, 2 Mbit/s']:.0f}"
for r in J["s"]["adaptivity"]:
    k = f"ad.{r['store_keys'] // 1000}k.{r['load']:.1f}."
    for m, t in (("cov_HE", "HE"), ("cov_R", "R"), ("cov_HE_outage", "out")): V[k + t], V[k + t + ".ci"] = pc(r["diff_" + m]), pc(r["diff_" + m + "_ci"])
V["ad.maxOut"] = f"{100 * max(-r['diff_cov_HE_outage'] for r in J['s']['adaptivity']):.1f}"
V["ad.maxR"], V["ad.maxHE"] = pc(max(r["diff_cov_R"] for r in J["s"]["adaptivity"])), f"{100 * max(abs(r['diff_cov_HE']) for r in J['s']['adaptivity']):.1f}"
sens_share = J["s"]["parameters"]["share_emergency"] + J["s"]["parameters"]["share_long"]
for x in (2, 5): V[f"fluid.greedy.{x}"], V[f"fluid.res.{x}"] = f"{min(100, 100 / x):.0f}", f"{min(100, 100 / (sens_share * x)):.0f}"
TAB["tls"] = [row(r["group"], r["auth"].replace("SHA2-", ""), n(r["cpu_median_us"]), n(r["client_bytes"]), n(r["server_bytes"]), f"{r['model_ms']['50 km, 100 Mbit/s']:.2f}", f"{r['model_ms']['50 km, 2 Mbit/s']:.1f}") for r in J["t"]["rows"]]
# ---------------------------------------------------------------- key reservation
S = pd.DataFrame(J["s"]["load_sweep"]); g = lambda l, p: S[(S.load.round(2) == l) & (S.policy == p)].iloc[0]
PN = dict(greedy="Take if available", exclusive="Sensitive only", static="Fixed 50\\% reserve", static90="Fixed 90\\% reserve", adaptive="Adaptive reserve"); R = []
for l in (.3, 1.0, 2.0, 5.0):
    for k, p in enumerate(PN):
        r = g(l, p); R.append((r"\midrule " if k == 0 and l > .3 else "") + row(f"{l:g}" if k == 0 else "", PN[p], f"{pc(r.cov_HE)}$\\pm${100 * r.cov_HE_ci:.1f}", pc(r.cov_R), pc(r.cov_HE_outage), pc(r.used_of_supply)))
        for c in ("cov_HE", "cov_R", "cov_HE_outage", "used_of_supply"): V[f"res.{p}.{l:g}.{c}"] = pc(r[c])
TAB["policy"] = R; V["res.gain2"], V["res.gain2.ci"] = pc(g(2.0, "adaptive").gain_HE_vs_greedy), f"{100 * g(2.0, 'adaptive').gain_HE_vs_greedy_ci:.1f}"
D = pd.DataFrame(J["s"]["distance_grid"]); x = D[(D.distance_km <= 75) & (D.sessions_per_s <= 20)]; V["res.metro.maxload"] = f"{x.load.max():.2f}"
Z = pd.DataFrame(J["s"]["sensitivity"]); z = Z[(Z.parameter == "store_keys") & (Z.value == 25_000) & (Z.policy == "adaptive")].sort_values("load"); V["res.small.R"], V["res.small.load"] = pc(z.cov_R.iloc[0]), f"{z.load.iloc[0]:g}"
# ---------------------------------------------------------------- contracts
C = J["c"]; TAB["gas"] = [row(k.capitalize(), n(C["gas_v1"][k]), n(C["gas_v2"][k]), f"{C['gas_v2'][k] / C['gas_v1'][k]:.2f}") for k in C["gas_v1"]]
V["abha.days"] = f"{C['abha_enumeration']['days_one_core']:.0f}"; V["abha.rate"] = f"{C['abha_enumeration']['measured_hashes_per_s_one_core'] / 1e6:.1f}"; V["abha.gpu"] = f"{C['abha_enumeration']['hours_at_assumed_gpu_rate']:.1f}"
V["gas.v1.fail"] = str(sum(not t["holds"] for t in C["tests"] if t["contract"] == "V1")); V["gas.v1.n"] = str(sum(t["contract"] == "V1" for t in C["tests"])); V["gas.v2.n"] = str(sum(t["contract"] == "V2" and t["holds"] for t in C["tests"]))
V["gas.sig.ecdsa"], V["gas.sig.mldsa65"], V["gas.sig.floor"] = n(C["signature_calldata_gas"]["ECDSA (64 B)"]), n(C["signature_calldata_gas"]["ML-DSA-65 (3309 B)"]), n(C["signature_calldata_gas_eip7623_floor"]["ML-DSA-65 (3309 B)"])
V["gas.v1.reg"], V["gas.v2.reg"] = n(C["gas_v1"]["register patient"]), n(C["gas_v2"]["register patient"])
V["gas.grant.ops"] = f"{C['max_ops_per_s_if_chain_did_nothing_else']['grant consent']:.0f}"
# ---------------------------------------------------------------- IDS, known attacks
MN = dict(LogReg="Logistic regression", RandomForest="Random forest", ExtraTrees="Extra trees", XGBoost="XGBoost", MLP="MLP", IsolationForest="Isolation forest$^{a}$"); R = []
for k, p in enumerate(("impr_time", "iomt_time")):
    R.append((r"\midrule " if k else "") + r"\multicolumn{10}{l}{\textit{" + ("Corrected CICIDS2017" if not k else "CICIoMT2024 (medical IoT)") + r"}} \\")
    for m in MN:
        s = EV[p]["summary"][m]; R.append(row(MN[m], pm(s["f1"]), f"{s['precision']['mean']:.4f}", f"{s['recall']['mean']:.4f}", f"{s['mcc']['mean']:.4f}", f"{s['pr_auc']['mean']:.4f}", pc(s["fpr"]["mean"], 3), pc(s["fnr"]["mean"], 2), pc(s["lowfpr_fpr"]["mean"], 2), pm(s["mc_macro_f1"], 3) if "mc_macro_f1" in s else "--"))
TAB["ids"] = R
TAB["ids_short"] = [row(MN[m], *[x for p in ("impr_time", "iomt_time") for s in (EV[p]["summary"][m],) for x in (f"{s['f1']['mean']:.4f}", pc(s["fpr"]["mean"], 2), f"{s['mc_macro_f1']['mean']:.3f}" if m != "IsolationForest" else "--")]) for m in MN]
PD = dict(orig_random=("CICIDS2017", "random, duplicates and port kept"), orig_dedup=("CICIDS2017", "random, de-duplicated, no port"), impr_random=("Corrected", "random, de-duplicated"), impr_time=("Corrected", "by time, de-duplicated"), iomt_random=("CICIoMT2024", "random"), iomt_time=("CICIoMT2024", "by time")); R = []
for p, (a, b) in PD.items():
    i, x, f = EV[p]["info"], EV[p]["summary"]["XGBoost"], EV[p]["summary"]["RandomForest"]
    R.append(row(a, b, pc(i["test_attack_rows_duplicated_in_train"]), pm(x["f1"]), pm(f["f1"]), pc(x["lowfpr_fpr"]["mean"], 2), f"{x['mc_macro_f1']['mean']:.3f}"))
    for m in MN:
        for c in ("f1", "recall", "precision"): V[f"ids.{p}.{m}.{c}"] = f"{EV[p]['summary'][m][c]['mean']:.4f}"
        for c in ("fpr", "fnr", "lowfpr_fpr"): V[f"ids.{p}.{m}.{c}"] = pc(EV[p]["summary"][m][c]["mean"], 3 if c == "fpr" else 2)
        if m != "IsolationForest": V[f"ids.{p}.{m}.mc"] = f"{EV[p]['summary'][m]['mc_macro_f1']['mean']:.3f}"
    V[f"ids.{p}.dup"], V[f"ids.{p}.dupatt"] = pc(i["test_rows_duplicated_in_train"]), pc(i["test_attack_rows_duplicated_in_train"])
TAB["protocol"] = R
x = EV["iomt_time"]["summary"]["XGBoost"]; V["ids.iomt.fpr.bg"], V["ids.iomt.fpr.ben"] = pc(x["fpr_background_of_attack_captures"]["mean"], 3), pc(x["fpr_benign_capture"]["mean"], 3)
P = {p: pd.read_csv(f"{RESULTS}/ids/perclass_{p}.csv") for p in ("impr_time", "iomt_time")}
cl = lambda p, c, k: float(P[p][(P[p].model == "XGBoost") & (P[p].cls == c)][k].iloc[0])
for key, p, c in (("arp", "iomt_time", "ARP Spoofing"), ("ddostcp", "iomt_time", "DDoS-TCP"), ("dostcp", "iomt_time", "DoS-TCP"), ("slowhttp", "impr_time", "DoS Slowhttptest"), ("heartbleed", "impr_time", "Heartbleed")):
    V[f"cls.{key}.f1"], V[f"cls.{key}.n"] = f"{cl(p, c, 'f1'):.2f}", n(cl(p, c, "n_test"))
# ---------------------------------------------------------------- IDS, unseen families, poisoning, ablation
R = []
for k, (key, nm) in enumerate((("ui", "Corrected CICIDS2017"), ("um", "CICIoMT2024"))):
    U = pd.DataFrame(J[key]["unseen"]); R.append((r"\midrule " if k else "") + r"\multicolumn{8}{l}{\textit{" + nm + r"}} \\")
    for f in dict.fromkeys(U.held_out):
        c = lambda m, h: pc(float(U[(U.held_out == f) & (U.model == m)][h].iloc[0]))
        R.append(row(f.replace("PortScan", "Port scan").replace("BruteForce", "Brute force").replace("WebAttack", "Web attack"), n(U[U.held_out == f].n_test.iloc[0]), c("XGBoost", "recall_thr05"), c("RandomForest", "recall_thr05"), c("XGBoost", "recall_at_1pct_val_fpr"), c("RandomForest", "recall_at_1pct_val_fpr"), c("MLP", "recall_at_1pct_val_fpr"), c("IsolationForest", "recall_at_1pct_val_fpr")))
        for m in ("XGBoost", "RandomForest", "IsolationForest"):
            V[f"uns.{key}.{f}.{m}.half"], V[f"uns.{key}.{f}.{m}.one"] = c(m, "recall_thr05") if m != "IsolationForest" else "--", c(m, "recall_at_1pct_val_fpr")
    fr = U[U.model == "XGBoost"].realised_fpr; V[f"uns.{key}.fpr.lo"], V[f"uns.{key}.fpr.hi"] = pc(fr.min(), 2), pc(fr.max(), 2)
    B = pd.DataFrame(J[key]["poisoning"])
    for m in ("RandomForest", "XGBoost"):
        for fl in (0, .2, .4): V[f"poi.{key}.{m}.{fl:g}"] = pc(float(B[(B.model == m) & (B.flip_fraction == fl)].recall.iloc[0]))
TAB["unseen"] = R; V["abl.min"] = f"{min(r['f1'] for r in J['ui']['ablation']):.4f}"; V["abl.full"] = f"{next(r['f1'] for r in J['ui']['ablation'] if r['dropped'] == 'none'):.4f}"
# ---------------------------------------------------------------- IDS, adversarial
W, K = pd.DataFrame(J["adv"]["rows"]), pd.DataFrame(J["ctl"]["rows"]); R = []
for m in ("XGBoost", "RandomForest", "MLP"):
    for l in ("small", "medium", "large", "very large"):
        r = W[(W.model == m) & (W.defence == "none") & (W.level == l)].iloc[0]; V[f"adv.{m}.{l}"] = pc(r.evasion_rate); V[f"adv.{m}.{l}.sd"] = pc(r.evasion_rate_sd); V[f"adv.{m}.{l}.rnd"] = pc(1 - r.recall_random / r.recall_clean)
for k, m in enumerate(("XGBoost", "RandomForest", "MLP")):
    for i, d in enumerate(("none", "attacks only", "attacks and benign")):
        a, b = (K[(K.model == m) & (K.defence == d) & (K.level == l)].iloc[0] for l in ("large", "very large"))
        R.append((r"\midrule " if i == 0 and k else "") + row(MN[m] if i == 0 else "", d.capitalize(), f"{a.f1_clean:.4f}", pc(a.evasion_rate), pc(b.evasion_rate), pc(a.fpr_benign_with_action, 2), pc(b.fpr_benign_with_action, 2)))
        for l, r in (("large", a), ("very large", b)): V[f"ctl.{m}.{d}.{l}.ev"], V[f"ctl.{m}.{d}.{l}.fp"] = pc(r.evasion_rate), pc(r.fpr_benign_with_action, 2)
TAB["control"] = R; x = K[K.defence == "attacks only"].fpr_benign_with_action; V["ctl.ao.lo"], V["ctl.ao.hi"] = f"{100 * x.min():.0f}", f"{100 * x.max():.0f}"
x = K[K.defence == "attacks and benign"]; V["ctl.ab.evhi"], V["ctl.ab.fplo"], V["ctl.ab.fphi"] = pc(x.evasion_rate.max()), pc(x.fpr_benign_with_action.min(), 2), pc(x.fpr_benign_with_action.max(), 2)
for r in J["adv"]["pgd"]: V[f"pgd.{r['eps']:g}"] = pc(r["recall"])
G = pd.DataFrame(J["adv"]["noise"]); V["noise.XGBoost.0.01"] = f"{float(G[(G.model == 'XGBoost') & (G.sigma == .01)].f1.iloc[0]):.2f}"; V["noise.XGBoost.0"] = f"{float(G[(G.model == 'XGBoost') & (G.sigma == 0)].f1.iloc[0]):.3f}"
F = pd.DataFrame(J["adv"]["fam"]); F = F[F.model == "RandomForest"].sort_values("evasion", ascending=False); V["adv.fam1"], V["adv.fam1.ev"], V["adv.fam2"], V["adv.fam2.ev"] = F.cls.iloc[0].replace(" - ", ": "), pc(F.evasion.iloc[0], 0), F.cls.iloc[1], pc(F.evasion.iloc[1], 0)
# ---------------------------------------------------------------- SHAP, alert load, data
for k in ("si", "sm"):
    V[f"shap.{k}.rho"], V[f"shap.{k}.jac"] = f"{J[k]['spearman_between_seeds']:.2f}", f"{J[k]['top10_jaccard']:.2f}"; V[f"shap.{k}.full"], V[f"shap.{k}.drop"] = f"{J[k]['drop_top10']['f1_full']:.4f}", f"{J[k]['drop_top10']['f1_without_top10']:.4f}"
O = pd.DataFrame(J["op"]["rows"]); O = O[(O.model == "XGBoost")]; R = []
for p, nm in (("impr_time", "Corrected CICIDS2017"), ("iomt_time", "CICIoMT2024")):
    for o in ("default", "0.1% target"):
        d = O[(O.protocol == p) & (O.operating_point == o)].set_index("prevalence"); R.append(row(nm if o == "default" else "", o.replace("%", r"\%").capitalize(), pc(d.recall.iloc[0], 2), pc(d.fpr.iloc[0], 3), *[pc(d.precision[z]) for z in (.01, .001, .0001)], n(round(d.false_alerts_per_day[.001], -1))))
        for z in (.01, .001, .0001): V[f"op.{p}.{o.split('%')[0]}.{z:g}"] = pc(d.precision[z])
        V[f"op.{p}.{o.split('%')[0]}.fa"] = n(round(d.false_alerts_per_day[.001], -1))
TAB["alerts"] = R
for k in ("do", "di", "dm"):
    for a, b in J[k].items():
        if isinstance(b, (int, float)) and not isinstance(b, bool): V[f"data.{k}.{a}"] = n(b) if float(b).is_integer() else str(b)


def render():
    f = {"numbers.tex": "% generated by research/paper_numbers.py -- do not edit\n" + "".join(f"\\expandafter\\def\\csname v@{k}\\endcsname{{{v}}}\n" for k, v in sorted(V.items()))}
    for k, r in TAB.items(): f[f"tab_{k}.tex"] = "% generated by research/paper_numbers.py -- do not edit\n" + "\n".join(r) + "\n"
    return f


if __name__ == "__main__":
    files = render()
    if "--check" in sys.argv:
        bad = [k for k, t in files.items() if not os.path.exists(f"{OUT}/{k}") or open(f"{OUT}/{k}").read() != t]
        print("stale or missing:", bad) if bad else print(f"OK: {len(V)} numbers and {len(TAB)} tables match results/"); sys.exit(bool(bad))
    os.makedirs(OUT, exist_ok=True)
    for k, t in files.items(): open(f"{OUT}/{k}", "w").write(t)
    print("wrote", len(V), "numbers,", len(TAB), "tables")
