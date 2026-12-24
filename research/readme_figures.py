"""Charts (from results/) and architecture diagram for README.md, light and dark.   python research/readme_figures.py"""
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


def architecture(mode, c):
    fill = dict(light="#f6f8fa", dark="#151b23")[mode]; o = []
    def text(x, y, t, size=13, color=c["ink"], weight="400", anchor="middle"): o.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{t}</text>')
    def box(x, y, w, h, title, sub=None, edge=c["ink2"], dash="", bg=c["bg"]):
        o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="{bg}" stroke="{edge}" stroke-width="1.4"{dash}/>'); m = x + w / 2
        text(m, y + h / 2 + (4.5 if sub is None else -3), title, 13.5, weight="600")
        if sub: text(m, y + h / 2 + 14, sub, 12, c["ink2"])
    def line(d, col, w=1.6, extra=""): o.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}"{extra}/>')
    arrow = lambda k: f' marker-end="url(#{k})"'; dash = ' stroke-dasharray="5 4"'
    for x, t in ((10, "Requesting hospital (HIU)"), (620, "Hospital holding the record (HIP)")):
        o.append(f'<rect x="{x}" y="92" width="250" height="203" rx="10" fill="{fill}" stroke="{c["grid"]}" stroke-width="1.2"/>'); text(x + 125, 281, t, 12.5, c["ink2"], "600")
    line("M245 118 H278 V42 H328", c["ink2"], extra=arrow("g")); line("M550 42 H602 V118 H633", c["ink2"], extra=arrow("g")); line("M745 108 V67", c["ink2"], extra=arrow("g"))
    line("M249 137 H631", c["blue"], 3.2, ' marker-start="url(#b)" marker-end="url(#b)"')
    line("M245 153 H292 V218 H330", c["orange"], extra=dash); line("M635 153 H588 V218 H550", c["orange"], extra=dash); line("M135 162 V188", c["ink2"], extra=arrow("g")); line("M745 188 V164", c["ink2"], extra=arrow("g"))
    box(25, 108, 220, 54, "Gateway"); box(25, 190, 220, 56, "Intrusion detection", "alerts only, blocks nothing"); box(635, 108, 220, 54, "Gateway"); box(635, 190, 220, 56, "Encrypted records", "AES-256-GCM")
    box(330, 17, 220, 50, "Consent manager"); box(635, 17, 220, 48, "Consent ledger", "salted commitments only"); box(330, 188, 220, 60, "QKD link and key stores", "reservation policy (simulated)", c["orange"], dash)
    text(286, 88, "consent request", 12, c["ink2"], anchor="start"); text(594, 88, "signed consent", 12, c["ink2"], anchor="end")
    text(440, 126, "ML-KEM-768 + X25519", 13.5, weight="600"); text(440, 157, "plus a QKD key if the policy grants it", 12, c["ink2"])
    mark = lambda i, col, z: f'<marker id="{i}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="{z}" markerHeight="{z}" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{col}"/></marker>'
    with open(f"{OUT}/architecture_{mode}.svg", "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 305" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif"><defs>{mark("g", c["ink2"], 7)}{mark("b", c["blue"], 4.2)}</defs>\n' + "\n".join(o) + "\n</svg>\n")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for m, c in MODE.items(): style(c); policy(m, c); unseen(m, c); architecture(m, c)
    print("wrote", sorted(os.listdir(OUT)))
