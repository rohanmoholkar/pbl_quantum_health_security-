"""Every figure of the paper, drawn only from results/*.json|csv.   python research/figures.py"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import RESULTS, ROOT, load_json

OUT = os.environ.get("FIGURES_DIR") or f"{ROOT}/ieee_paper_latex/figures"
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
INK, INK2, GRID = "#191919", "#666666", "#e4e4e4"
RAMP = ["#a9cdf5", "#6aa8ec", "#257de0", "#154f94", "#0a2b52"]
plt.rcParams.update({"font.family": "serif", "font.serif": ["STIXGeneral"], "mathtext.fontset": "stix", "font.size": 8, "axes.labelsize": 8,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "text.color": INK, "xtick.color": INK2, "ytick.color": INK2, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .5, "axes.linewidth": .6, "axes.axisbelow": True,
    "legend.frameon": False, "legend.fontsize": 7, "lines.linewidth": 1.6, "pdf.fonttype": 42, "svg.hashsalt": "x"})


def save(fig, name):
    fig.savefig(f"{OUT}/{name}.pdf", bbox_inches="tight", pad_inches=.02, metadata={"CreationDate": None, "Producer": None, "Creator": None})
    plt.close(fig); print("wrote", name)


def pos(y): y = np.array([np.nan if v is None else v for v in y], float); return np.where(y > 0, y, np.nan)


def qkd():
    d = load_json("qkd/summary.json"); c = pd.DataFrame(d["curve"]); f = d["finite"]
    fig, ax = plt.subplots(figsize=(3.5, 2.7))
    ax.semilogy(c.L, pos(c.plob_bps), color=INK2, lw=.9, ls=":", label="Repeaterless bound (PLOB)")
    ax.semilogy(c.L, pos(c.legacy_bps), color=INK2, ls="--", lw=1.2, label="Constant 3% error-rate approximation")
    ax.semilogy(c.L, pos(c.decoy_asym_bps), color=BLUE, label="Vacuum+weak decoy, asymptotic")
    k = f["10000000"]; ax.semilogy([r["L"] for r in k], pos([r["rate"] * 1e9 for r in k]), color=AQUA, ls="-.", label=r"Finite key, $n_X=10^7$")
    ax.semilogy(c.L, pos(c.no_decoy_opt_bps), color=ORANGE, ls=(0, (4, 1)), label=r"No decoy states, optimal $\mu$")
    ax.set(xlabel="Fibre length (km)", ylabel="Secret key rate (bit/s)", xlim=(0, 200), ylim=(10, 1e13))
    ax.text(3, 25, r"No decoy, $\mu=0.5$: zero at all distances", fontsize=6.5, color=INK2); ax.legend(loc="upper right", handlelength=2.6)
    save(fig, "qkd_rate")
    fig, (a, b) = plt.subplots(1, 2, figsize=(3.5, 1.7), constrained_layout=True)
    a.semilogy(c.L, c.transmittance, color=BLUE); a.set(xlabel="Fibre length (km)", ylabel="Channel transmittance", xlim=(0, 200))
    b.plot(c.L, 100 * c.qber_signal, color=BLUE); b.axhline(3, color=INK2, ls="--", lw=1.1); b.text(4, 4, "constant 3% approximation", fontsize=6.5, color=INK2)
    b.set(xlabel="Fibre length (km)", ylabel="QBER of signal states (%)", xlim=(0, 200), ylim=(0, 25)); save(fig, "qkd_channel")
    fig, axs = plt.subplots(2, 2, figsize=(3.5, 3.3), sharex=True, sharey=True, constrained_layout=True)
    T = dict(eta_det=("Detector efficiency", lambda v: f"{float(v):.0%}"), alpha_db_per_km=("Fibre loss (dB/km)", str), p_dark_per_gate=("Dark counts per gate", lambda v: f"$10^{{{int(round(np.log10(float(v))))}}}$"))
    for ax, (p, (t, fm)) in zip(axs.flat, T.items()):
        for col, (v, s) in zip(RAMP, d["sweeps"][p].items()): ax.semilogy(s["L"], pos(s["bps"]), color=col, label=fm(v), lw=1.3)
        ax.set_title(t, fontsize=7.5, loc="left")
    for col, (n, k) in zip(RAMP, f.items()): axs[1, 1].semilogy([r["L"] for r in k], pos([r["rate"] * 1e9 for r in k]), color=col, lw=1.3, label=f"$10^{{{len(n) - 1}}}$")
    axs[1, 1].set_title("Finite block size (bits)", fontsize=7.5, loc="left")
    for ax in axs.flat: ax.set(xlim=(0, 260), ylim=(10, 1e8)); ax.legend(fontsize=6, loc="upper right", handlelength=1.2, labelspacing=.2)
    fig.supxlabel("Fibre length (km)", fontsize=8); fig.supylabel("Secret key rate (bit/s)", fontsize=8); save(fig, "qkd_sensitivity")


def pqc():
    t = pd.DataFrame(load_json("pqc/summary.json")["timings"])
    fig, axs = plt.subplots(1, 2, figsize=(7.1, 2.5), constrained_layout=True)
    for ax, cls, ops, ttl in ((axs[0], "KEM", ("keygen", "encaps", "decaps"), "Key establishment"), (axs[1], "SIG", ("keygen", "sign", "verify"), "Digital signatures")):
        d = t[t.cls == cls]; names = list(dict.fromkeys(d.algorithm))[::-1]
        for op, col, mk in zip(ops, (BLUE, ORANGE, AQUA), "osD"):
            v = d[d.op == op].set_index("algorithm").median_us
            ax.scatter([v[n] for n in names], range(len(names)), color=col, marker=mk, s=26, edgecolor="white", linewidth=.7, label=op, zorder=3)
        ax.set_xscale("log"); ax.set_yticks(range(len(names)), names); ax.set_xlabel(r"Median time per operation ($\mu$s, log scale)"); ax.set_title(ttl, fontsize=8, loc="left", x=-.3); ax.grid(axis="y", lw=.3)
        ax.legend(ncol=3, loc="lower right", bbox_to_anchor=(1.02, .97), handletextpad=.1, columnspacing=.9)
    save(fig, "pqc_latency")


FAMILY = {"impr_time": {"DoS": ["DoS ", "Heartbleed"], "DDoS": ["DDoS"], "PortScan": ["Portscan", "Infiltration - Portscan"], "BruteForce": ["FTP-Patator", "SSH-Patator"], "Botnet": ["Botnet"], "WebAttack": ["Web Attack"]},
          "iomt_time": {"DoS": ["DoS-"], "DDoS": ["DDoS-"], "Recon": ["Recon"], "MQTT": ["MQTT"], "ARP spoofing": ["ARP"]}}


def seen_recall(p, model="XGBoost"):
    d = pd.read_csv(f"{RESULTS}/ids/perclass_{p}.csv"); d = d[d.model == model]
    return {f: float(np.average(g.detected_as_attack, weights=g.n_test)) for f, pre in FAMILY[p].items() if len(g := d[[any(c.startswith(q) for q in pre) for c in d.cls]])}


def ids():
    fig, axs = plt.subplots(2, 1, figsize=(3.5, 3.5), sharex=True, height_ratios=[6, 5], constrained_layout=True)
    for ax, p, ttl in ((axs[0], "impr_time", "Corrected CICIDS2017"), (axs[1], "iomt_time", "CICIoMT2024 (medical IoT)")):
        u = pd.DataFrame(load_json(f"ids/unseen_{p}.json")["unseen"]); u = u[u.model == "XGBoost"].set_index("held_out"); s = seen_recall(p); fam = list(s)[::-1]
        for i, f in enumerate(fam): ax.plot([u.recall_thr05[f], s[f]], [i, i], color=GRID, lw=2.5, zorder=1)
        for v, col, mk, lb in ((s, INK2, "o", "family seen in training"), (u.recall_at_1pct_val_fpr, AQUA, "D", "unseen, threshold at 1% FPR"), (u.recall_thr05, ORANGE, "s", "unseen, default threshold")):
            ax.scatter([v[f] for f in fam], range(len(fam)), color=col, marker=mk, s=28, edgecolor="white", linewidth=.7, zorder=3, label=lb, clip_on=False)
        ax.set_yticks(range(len(fam)), fam); ax.set_title(ttl, fontsize=8, loc="left"); ax.set_xlim(-.02, 1.02); ax.grid(axis="y", lw=0)
    axs[1].set_xlabel("Recall of that attack family (XGBoost)"); fig.legend(*axs[0].get_legend_handles_labels(), loc="outside upper center", ncol=2, fontsize=6.5, handletextpad=.1); save(fig, "ids_unseen")

    a = load_json("ids/adversarial.json"); r = pd.DataFrame(a["rows"]); r = r[r.defence == "none"]; ctl = pd.DataFrame(load_json("ids/adversarial_control.json")["rows"])
    fig, (x, y) = plt.subplots(1, 2, figsize=(7.1, 2.1), constrained_layout=True, width_ratios=[1, 1.15]); lv = ["small", "medium", "large", "very large"]
    for m, col, mk, off in (("XGBoost", BLUE, "o", -.05), ("RandomForest", ORANGE, "s", 0), ("MLP", AQUA, "D", .05)):
        d = r[r.model == m].set_index("level").loc[lv]; xs = np.arange(5) + off
        x.errorbar(xs, 100 * np.r_[d.recall_clean.iloc[0], d.recall_adaptive], 100 * np.r_[d.recall_clean_sd.iloc[0], d.recall_adaptive_sd], color=col, marker=mk, ms=5, mec="white", mew=.6, capsize=0, elinewidth=.9, label=m.replace("RandomF", "Random f"))
    x.set_xticks(range(5), ["none"] + lv); x.set(xlabel="Allowed change to attacker's own packets", ylabel="Attack recall (%)", ylim=(0, 102)); x.legend(loc="lower left"); x.set_title("(a) Adaptive evasion, undefended models", fontsize=8, loc="left")
    d = ctl[ctl.level == "very large"]; D = ["none", "attacks only", "attacks and benign"]; M = ["XGBoost", "RandomForest", "MLP"]
    for i, (df_, col) in enumerate(zip(D, (INK2, ORANGE, BLUE))):
        v = [100 * d[(d.model == m) & (d.defence == df_)].fpr_benign_with_action.iloc[0] for m in M]
        b = y.bar(np.arange(3) + (i - 1) * .26, v, .24, color=col, label={"none": "no augmentation", "attacks only": "augment attacks only", "attacks and benign": "augment attacks and benign"}[df_])
        for q, t in zip(b, v): y.text(q.get_x() + .12, t + 1.5, f"{t:.1f}", ha="center", fontsize=6.5)
    y.set_xticks(range(3), ["XGBoost", "Random forest", "MLP"]); y.set(ylabel="Benign flows flagged (%)", ylim=(0, 125)); y.grid(axis="x", lw=0); y.legend(loc="upper center", ncol=3, fontsize=6.5, handlelength=1, columnspacing=.8)
    y.set_title("(b) Control: same edits applied to benign flows", fontsize=8, loc="left"); save(fig, "ids_adversarial")

    fig, axs = plt.subplots(1, 2, figsize=(7.1, 2.1), constrained_layout=True)
    for ax, p, t in ((axs[0], "impr_time", "Corrected CICIDS2017"), (axs[1], "iomt_time", "CICIoMT2024 (medical IoT)")):
        s = load_json(f"ids/shap_{p}.json")["top"][:10][::-1]
        ax.barh(range(10), [q["mean_abs_shap"] for q in s], .62, xerr=[q["sd"] for q in s], color=BLUE, error_kw=dict(ecolor=INK2, elinewidth=.8))
        ax.set_yticks(range(10), [q["feature"] for q in s], fontsize=6.5); ax.set_title(t, fontsize=8, loc="left"); ax.set_xlabel("Mean |SHAP| (log-odds); bar = SD over 5 seeds"); ax.grid(axis="y", lw=0)
    save(fig, "ids_shap")

    c = load_json("ids/eval_iomt_time.json")["confusion"]["XGBoost"]; M = np.array(c["matrix"]); M = M / M.sum(1, keepdims=True); n = len(M)
    from matplotlib.colors import LinearSegmentedColormap
    fig, ax = plt.subplots(figsize=(3.5, 3.3)); im = ax.imshow(M, cmap=LinearSegmentedColormap.from_list("b", ["#ffffff", "#6aa8ec", "#0a2b52"]), vmin=0, vmax=1); ax.grid(False)
    ax.set_xticks(range(n), c["labels"], rotation=90, fontsize=5.5); ax.set_yticks(range(n), c["labels"], fontsize=5.5); ax.set(xlabel="Predicted", ylabel="True")
    for i in range(n):
        for j in range(n):
            if M[i, j] >= .02: ax.text(j, i, f"{M[i, j]:.2f}".lstrip("0"), ha="center", va="center", fontsize=4.2, color="white" if M[i, j] > .5 else INK)
    fig.colorbar(im, ax=ax, fraction=.045, pad=.02).ax.tick_params(labelsize=6); save(fig, "ids_confusion")


def adaptive():
    d = pd.DataFrame(load_json("adaptive/simulation.json")["load_sweep"]); fig, axs = plt.subplots(1, 2, figsize=(3.5, 2.1), sharey=True, constrained_layout=True)
    for ax, k, t in ((axs[0], "cov_HE", "(a) Sensitive sessions"), (axs[1], "cov_R", "(b) Routine sessions")):
        for p, col, mk, ls, lb in (("greedy", ORANGE, "s", "-", "take if available"), ("exclusive", YELLOW, "^", "-", "sensitive only"), ("static", AQUA, "D", "--", "fixed 50% reserve"), ("adaptive", BLUE, "o", "-", "adaptive reserve")):
            q = d[d.policy == p]; ax.plot(q.load, 100 * q[k], color=col, marker=mk, ms=4, mec="white", mew=.5, ls=ls, lw=1.3, label=lb)
        ax.set_xscale("log"); ax.set_xticks([.1, .3, 1, 3, 8], ["0.1", "0.3", "1", "3", "8"]); ax.minorticks_off(); ax.set_title(t, fontsize=8, loc="left")
    axs[0].set(ylabel="Sessions with a QKD key (%)", ylim=(-3, 103)); fig.supxlabel("Key demand / key supply", fontsize=8); fig.legend(*axs[0].get_legend_handles_labels(), loc="outside upper center", ncol=2, fontsize=6.5); save(fig, "adaptive_policy")


if __name__ == "__main__":
    qkd(); pqc(); ids(); adaptive()
