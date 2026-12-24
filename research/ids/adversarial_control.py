"""Control for the augmentation defence: does it detect attacks, or only the traces of the perturbation itself?

Applies the same (harmless) pad/slow/dummy actions to BENIGN flows. If an augmented model flags those, its robustness is an
artefact. A second defence augments benign AND attack flows, so the action alone carries no label information.
Usage: python adversarial_control.py <seed>        then   python merge_parts.py control
"""
import json, sys
from evasion import *

seed = int(sys.argv[1])
rng = np.random.default_rng(seed)
a, _ = capped(itr, lab, dict(benign=30_000, attack=2_500), rng); b, w = capped(ite, lab, dict(benign=20_000, attack=300), rng)
Xa, Xb = (df[feats].iloc[i].to_numpy(np.float32) for i in (a, b)); y, yb = (lab[a] != "BENIGN").astype(int), (lab[b] != "BENIGN").astype(int)
Xm, Xn = Xb[yb == 1], Xb[yb == 0]; out = []
aug = lambda Z: np.concatenate([act(Z, *draw(rng, len(Z), l)) for l in ("medium", "very large")])
adv, ben = aug(Xa[y == 1]), aug(Xa[y == 0])
sets = {"none": (Xa, y), "attacks only": (np.r_[Xa, adv], np.r_[y, np.ones(len(adv), int)]),
        "attacks and benign": (np.r_[Xa, adv, ben], np.r_[y, np.ones(len(adv), int), np.zeros(len(ben), int)])}
for name in ("RandomForest", "XGBoost", "MLP"):
    for d, (X_, y_) in sets.items():
        m = make(name, seed).fit(np.nan_to_num(X_, nan=0., posinf=0., neginf=0.) if name == "RandomForest" else X_, y_)
        r = binary_metrics(yb, prob(name, m, Xb), .5, w); s0 = prob(name, m, Xm); det = s0 >= .5
        for lvl in ("large", "very large"):
            s, _ = attack(name, m, Xm, lvl, rng, Q)
            out.append(dict(model=name, defence=d, level=lvl, seed=seed, f1_clean=r["f1"], fpr_clean=float((prob(name, m, Xn) >= .5).mean()),
                            fpr_benign_with_action=float((prob(name, m, act(Xn, *draw(rng, len(Xn), lvl))) >= .5).mean()),
                            evasion_rate=float((s[det] < .5).mean())))
os.makedirs(f"{ROOT}/results/ids/parts", exist_ok=True)
json.dump(out, open(f"{ROOT}/results/ids/parts/ctl_{seed}.json", "w"), default=float)
