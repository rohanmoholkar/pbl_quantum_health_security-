"""Robustness on corrected CICIDS2017 flows (time-ordered split): adaptive evasion, attacks-only augmentation, Gaussian noise, PGD.

python adversarial.py <seed>        then   python merge_parts.py adversarial
"""
import json, sys
from evasion import *

rows, clean, noise, pgd, fam = [], [], [], [], []
ctrl = np.array([not c.startswith("Bwd") and c not in ("Protocol", "Total Bwd packets", "Total Length of Bwd Packet", "ICMP Code", "ICMP Type") for c in feats], float)
seeds = [int(sys.argv[1])] if len(sys.argv) > 1 else CFG["seeds"]
for seed in seeds:
    rng = np.random.default_rng(seed)
    a, _ = capped(itr, lab, dict(benign=30_000, attack=2_500), rng); b, w = capped(ite, lab, dict(benign=40_000, attack=400), rng)
    Xa, Xb = (df[feats].iloc[i].to_numpy(np.float32) for i in (a, b)); y, yb = (lab[a] != "BENIGN").astype(int), (lab[b] != "BENIGN").astype(int)
    Xm = Xb[yb == 1]; lm = lab[b][yb == 1]
    if seed == seeds[0]:
        I = act(Xm, np.zeros(len(Xm)), np.ones(len(Xm)), np.zeros(len(Xm)))
        ident = float(np.nanmax(np.abs(I - Xm) / np.maximum(np.abs(Xm), 1)))
        assert ident < 1e-3, f"identity action must not change a record: {ident}"
    att = Xa[y == 1]; Xaug = np.r_[Xa] + 0
    adv = np.concatenate([act(att, *draw(rng, len(att), l)) for l in ("medium", "very large")])
    for name in ("RandomForest", "XGBoost", "MLP"):
        for defence in ("none", "augmented"):
            X_, y_ = (Xa, y) if defence == "none" else (np.r_[Xa, adv], np.r_[y, np.ones(len(adv), int)])
            m = make(name, seed).fit(np.nan_to_num(X_, nan=0., posinf=0., neginf=0.) if name == "RandomForest" else X_, y_)
            r = binary_metrics(yb, prob(name, m, Xb), .5, w); clean.append(dict(model=name, defence=defence, seed=seed, f1=r["f1"], recall=r["recall"], fpr=r["fpr"]))
            s0 = prob(name, m, Xm); det = s0 >= .5
            for lvl in LEVELS:
                rnd = prob(name, m, act(Xm, *draw(rng, len(Xm), lvl)))
                s, _ = attack(name, m, Xm, lvl, rng, Q)
                rows.append(dict(model=name, defence=defence, level=lvl, seed=seed, recall_clean=det.mean(), recall_random=(rnd >= .5).mean(),
                                 recall_adaptive=(s >= .5).mean(), evasion_rate=float((s[det] < .5).mean())))
                if lvl == "large" and defence == "none":
                    fam += [dict(model=name, seed=seed, cls=c, evasion=float((s[det & (lm == c)] < .5).mean())) for c in np.unique(lm) if (det & (lm == c)).sum() >= 20]
            if defence == "none":
                sd = np.nanstd(Xa, 0)
                for sig in (0, .01, .02, .05, .1, .2, .5):
                    Z = Xb + rng.normal(0, 1, Xb.shape).astype(np.float32) * sd * sig
                    q = binary_metrics(yb, prob(name, m, Z), .5, w); noise.append(dict(model=name, sigma=sig, seed=seed, f1=q["f1"], recall=q["recall"], fpr=q["fpr"]))
                if name == "MLP":
                    for eps in (0, .05, .1, .2, .5): pgd.append(dict(eps=eps, seed=seed, recall=float((pgd_mlp(m, Xm, eps, ctrl) >= .5).mean())))
    print("seed", seed, "done", flush=True)
os.makedirs(f"{ROOT}/results/ids/parts", exist_ok=True)
json.dump(dict(rows=rows, clean=clean, noise=noise, pgd=pgd, fam=fam), open(f"{ROOT}/results/ids/parts/adv_{'_'.join(map(str, seeds))}.json", "w"), default=float)
