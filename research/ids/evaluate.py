"""Model comparison for one protocol over the configured seeds.   python evaluate.py <protocol> [n_seeds]"""
import sys
import numpy as np, pandas as pd
from pipeline import *
from common import save_json

protocol = sys.argv[1]
seeds = CFG["seeds"][: int(sys.argv[2]) if len(sys.argv) > 2 else None]
df, feats, trm, tem = load(protocol)
lab = df.label.astype(str).to_numpy()
idx_tr, idx_te = np.flatnonzero(trm), np.flatnonzero(tem)
h = pd.util.hash_pandas_object(df[feats], index=False).to_numpy()
leak = np.isin(h[idx_te], h[idx_tr])
info = dict(protocol=protocol, n_features=len(feats), rows_train=len(idx_tr), rows_test=len(idx_te), seeds=seeds,
            attack_prevalence_test=float((lab[idx_te] != "BENIGN").mean()),
            test_rows_duplicated_in_train=float(leak.mean()),
            test_attack_rows_duplicated_in_train=float(leak[lab[idx_te] != "BENIGN"].mean()))
print(info, flush=True)
cap = df.capture.to_numpy() if "capture" in df else None
runs, perclass, curves, cms = [], [], {}, {}
for seed in seeds:
    rng = np.random.default_rng(seed)
    a, _ = capped(idx_tr, lab, CAP_TRAIN, rng)
    b, w = capped(idx_te, lab, CAP_TEST, rng)
    # 15% of the capped training rows are held out to choose the low-FPR operating threshold
    nval = int(0.15 * len(a)); val, a = a[:nval], a[nval:]
    Xtr, Xva, Xte = (df[feats].to_numpy(np.float32)[i] for i in (a, val, b)) if len(df) < 1 else (
        df[feats].iloc[i].to_numpy(np.float32) for i in (a, val, b))
    ltr, lte, y = lab[a], lab[b], (lab[b] != "BENIGN").astype(int)
    for name in SUPERVISED + ["IsolationForest"]:
        m, classes, sec = fit(name, seed, Xtr, ltr)
        s = attack_score(m, name, prep(name, Xte), classes)
        sv = attack_score(m, name, prep(name, Xva), classes)
        ben = sv[lab[val] == "BENIGN"]
        thr_low = float(np.quantile(ben, 1 - CFG["ids"]["threshold_fpr"], method="higher")) + 1e-9
        thr = 0.5 if name != "IsolationForest" else float(np.quantile(ben, 0.99))
        r = dict(model=name, seed=seed, fit_seconds=sec, **binary_metrics(y, s, thr, w),
                 tpr_at_fpr_1e2=tpr_at_fpr(y, s, w, 1e-2), tpr_at_fpr_1e3=tpr_at_fpr(y, s, w, 1e-3))
        low = binary_metrics(y, s, thr_low, w)
        r.update(lowfpr_threshold=thr_low, lowfpr_recall=low["recall"], lowfpr_fpr=low["fpr"])
        if cap is not None:   # benign false alarms: dedicated benign capture vs. background traffic during attacks
            bc = cap[b] == "Benign"; neg = y == 0
            r["fpr_benign_capture"] = float(np.average(s[neg & bc] >= thr, weights=w[neg & bc]))
            r["fpr_background_of_attack_captures"] = float(np.average(s[neg & ~bc] >= thr, weights=w[neg & ~bc]))
        if name != "IsolationForest":
            pred = classes[m.predict_proba(prep(name, Xte)).argmax(1)]
            allc = np.unique(lte)
            P, R, F, S = precision_recall_fscore_support(lte, pred, labels=allc, sample_weight=w, zero_division=0)
            r.update(mc_macro_precision=P.mean(), mc_macro_recall=R.mean(), mc_macro_f1=F.mean(),
                     mc_weighted_f1=float(np.average(F, weights=S)))
            for c, p_, r_, f_ in zip(allc, P, R, F):
                k = lte == c
                perclass.append(dict(model=name, seed=seed, cls=c, n_test=int((lab[idx_te] == c).sum()), precision=p_, recall=r_,
                                     f1=f_, detected_as_attack=float((s[k] >= thr).mean()) if c != "BENIGN" else np.nan))
            if seed == seeds[0] and name in ("RandomForest", "XGBoost"):
                cms[name] = dict(labels=list(allc), matrix=confusion_matrix(lte, pred, labels=allc, sample_weight=w).round(1).tolist())
        if seed == seeds[0]:
            f, t, _ = roc_curve(y, s, sample_weight=w)
            g = np.unique(np.concatenate([[0], np.logspace(-5, 0, 160)]))
            curves[name] = dict(fpr=g.tolist(), tpr=np.interp(g, f, t).tolist())
        runs.append(r)
        print(f"{protocol} s{seed} {name:<16} {sec:5.1f}s F1 {r['f1']:.4f} rec {r['recall']:.4f} fpr {r['fpr']:.5f} "
              f"AUC {r['roc_auc']:.4f} PR {r['pr_auc']:.4f} mcF1 {r.get('mc_macro_f1', float('nan')):.4f}", flush=True)
from scipy.stats import t as tdist
R = pd.DataFrame(runs); num = [c for c in R.columns if c not in ("model", "seed")]
tc = tdist.ppf(0.975, max(len(seeds) - 1, 1))
summary = {m: {c: dict(mean=float(g[c].mean()), ci95=float(tc * g[c].std(ddof=1) / np.sqrt(len(g))) if len(g) > 1 else None)
               for c in num if g[c].notna().any()} for m, g in R.groupby("model")}
pc = pd.DataFrame(perclass).groupby(["model", "cls"]).agg(n_test=("n_test", "first"), precision=("precision", "mean"),
     recall=("recall", "mean"), f1=("f1", "mean"), detected_as_attack=("detected_as_attack", "mean"),
     detected_sd=("detected_as_attack", "std")).reset_index()
R.to_csv(f"{ROOT}/results/ids/runs_{protocol}.csv", index=False)
pc.to_csv(f"{ROOT}/results/ids/perclass_{protocol}.csv", index=False)
save_json(f"ids/eval_{protocol}.json", dict(info=info, summary=summary, curves=curves, confusion=cms))
