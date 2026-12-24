"""Two charts for README.md, light and dark, drawn from results/.   python research/readme_figures.py"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, load_json
from figures import seen_recall

OUT = f"{ROOT}/docs/assets"
MODE = dict(light=dict(blue="#257de0", orange="#f47230", ink="#191919", ink2="#59636e", grid="#e4e4e4", bg="#ffffff"),
            dark=dict(blue="#338ced", orange="#e76624", ink="#f0f6fc", ink2="#9198a1", grid="#2a313c", bg="#0d1117"))


def style(c):
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 11, "svg.hashsalt": "x", "text.color": c["ink"],
        "axes.labelcolor": c["ink2"], "xtick.color": c["ink2"], "ytick.color": c["ink2"], "axes.edgecolor": c["grid"], "axes.spines.top": False, "axes.spines.right": False,
        "axes.spines.left": False, "axes.grid": True, "axes.grid.axis": "y", "grid.color": c["grid"], "grid.linewidth": .8, "axes.axisbelow": True, "xtick.major.size": 0, "ytick.major.size": 0})


def save(fig, name): fig.savefig(f"{OUT}/{name}.svg", transparent=True, metadata={"Date": None, "Creator": None}); plt.close(fig)


def policy(mode, c):
    d = pd.DataFrame(load_json("adaptive/simulation.json")["load_sweep"]); fig, ax = plt.subplots(figsize=(6, 3.9), constrained_layout=True)
    for p, col, lab, xy, va in (("static90", c["blue"], "90% of the store reserved", (.28, 102.5), "bottom"), ("greedy", c["orange"], "First come, first served", (.98, 62), "top")):
        q = d[d.policy == p]; ax.plot(q.load, 100 * q.cov_HE, color=col, lw=2.2, marker="o", ms=7, mec=c["bg"], mew=1.5)
        ax.text(*xy, lab, color=c["ink"], va=va, ha="left" if p == "static90" else "right", weight="bold", fontsize=10.5)
        y = 100 * float(q[q.load.round(2) == 2].cov_HE.iloc[0]); ax.annotate(f"{y:.0f}%", (2, y), (8, 7), textcoords="offset points", color=c["ink"], fontsize=10.5)
    ax.set_xscale("log"); ax.set_xticks([.1, .3, 1, 2, 5, 8], ["0.1", "0.3", "1", "2", "5", "8"]); ax.minorticks_off(); ax.set(ylim=(0, 112), xlabel="Key demand / key supply (log scale)"); ax.set_yticks([0, 25, 50, 75, 100], ["0", "25", "50", "75", "100%"])
    ax.set_title("Sensitive sessions that get a QKD key (simulated)", loc="left", fontsize=12, weight="bold", color=c["ink"], pad=12); save(fig, f"key_reservation_{mode}")


def unseen(mode, c):
    rows = []
    for p, tag in (("impr_time", "CICIDS2017"), ("iomt_time", "medical IoT")):
        s = seen_recall(p); u = {r["held_out"]: r["recall_thr05"] for r in load_json(f"ids/unseen_{p}.json")["unseen"] if r["model"] == "XGBoost"}
        rows += [(f, tag, 100 * s[f], 100 * u[f]) for f in u if f in s]
    names = dict(BruteForce="Brute force", PortScan="Port scan", WebAttack="Web attack", ARP="ARP spoofing", Spoofing="ARP spoofing"); rows.sort(key=lambda r: (r[3], r[2]), reverse=True)
    fig, ax = plt.subplots(figsize=(6, 3.9), constrained_layout=True); y = np.arange(len(rows))
    off = np.array([.2 if abs(r[2] - r[3]) < 3 else 0 for r in rows])      # equal values: show both marks, one above the other
    ax.hlines(y, [r[3] for r in rows], [r[2] for r in rows], color=c["grid"], lw=3, zorder=1)
    ax.scatter([r[2] for r in rows], y + off, s=62, color=c["blue"], ec=c["bg"], lw=1.2, zorder=3, label="Seen in training"); ax.scatter([r[3] for r in rows], y - off, s=62, marker="s", color=c["orange"], ec=c["bg"], lw=1.2, zorder=2.5, label="Withheld from training")
    ax.set_yticks(y, [f"{names.get(r[0], r[0])} ({r[1]})" for r in rows], fontsize=9.5); ax.grid(axis="y", visible=False); ax.grid(axis="x", visible=True); ax.set_xticks([0, 25, 50, 75, 100], ["0", "25", "50", "75", "100%"]); ax.set_xlim(-3, 103)
    fig.suptitle("Attack flows detected by XGBoost (measured)", x=.01, ha="left", fontsize=12, weight="bold", color=c["ink"]); fig.legend(*ax.get_legend_handles_labels(), loc="outside lower center", ncol=2, frameon=False, fontsize=10, labelcolor=c["ink"], handletextpad=.2)
    save(fig, f"unseen_attacks_{mode}")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for m, c in MODE.items(): style(c); policy(m, c); unseen(m, c)
    print("wrote", sorted(os.listdir(OUT)))
