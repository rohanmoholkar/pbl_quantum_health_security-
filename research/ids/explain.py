"""SHAP for the binary XGBoost detector, with checks that the ranking can be trusted.   python explain.py {impr_time|iomt_time}

Exact TreeSHAP values come from XGBoost (pred_contribs, log-odds scale). SHAP explains the MODEL, not the cause of an attack, so we also
report (i) rank stability across seeds, (ii) features nearly collinear with the top ones, (iii) performance after deleting the top 10.
"""
import sys
import xgboost as xgb
from scipy.stats import spearmanr
from pipeline import *
from common import save_json

protocol = sys.argv[1]
df, feats, trm, tem = load(protocol); lab = df.label.astype(str).to_numpy()
itr, ite = np.flatnonzero(trm), np.flatnonzero(tem); imp, drop, F = [], [], np.array(feats)
for seed in CFG["seeds"]:
    rng = np.random.default_rng(seed)
    a, _ = capped(itr, lab, dict(benign=30_000, attack=2_500), rng); b, w = capped(ite, lab, dict(benign=20_000, attack=1_000), rng)
    Xa, Xb = (df[feats].iloc[i].to_numpy(np.float32) for i in (a, b)); y, yb = (lab[a] != "BENIGN").astype(int), (lab[b] != "BENIGN").astype(int)
    m = make("XGBoost", seed).fit(Xa, y); k = rng.choice(len(b), 4000, replace=False)
    c = m.get_booster().predict(xgb.DMatrix(Xb[k]), pred_contribs=True)
    margin = m.get_booster().predict(xgb.DMatrix(Xb[k]), output_margin=True); assert np.abs(c.sum(1) - margin).max() < 1e-2   # additivity
    imp.append(np.abs(c[:, :-1]).mean(0)); top = np.argsort(-imp[-1])[:10]; keep = np.setdiff1d(np.arange(len(feats)), top)
    f = lambda cols: binary_metrics(yb, make("XGBoost", seed).fit(Xa[:, cols], y).predict_proba(Xb[:, cols])[:, 1], .5, w)
    full, less = f(np.arange(len(feats))), f(keep); drop.append(dict(seed=seed, f1_full=full["f1"], f1_without_top10=less["f1"], recall_without_top10=less["recall"]))
I = np.array(imp); mean = I.mean(0); order = np.argsort(-mean)[:15]
pairs = [(i, j) for i in range(len(I)) for j in range(i)]
C = pd.DataFrame(np.nan_to_num(Xa)).corr("spearman").abs().to_numpy()
top = [dict(feature=F[i], mean_abs_shap=float(mean[i]), sd=float(I[:, i].std(ddof=1)), collinear_with=[str(F[j]) for j in np.argsort(-np.nan_to_num(C[i])) if j != i and C[i, j] > .95][:4]) for i in order]
out = dict(protocol=protocol, top=top, spearman_between_seeds=float(np.mean([spearmanr(I[i], I[j])[0] for i, j in pairs])),
           top10_jaccard=float(np.mean([len(set(np.argsort(-I[i])[:10]) & set(np.argsort(-I[j])[:10])) / len(set(np.argsort(-I[i])[:10]) | set(np.argsort(-I[j])[:10])) for i, j in pairs])),
           drop_top10=pd.DataFrame(drop).mean().drop("seed").to_dict())
save_json(f"ids/shap_{protocol}.json", out); print(protocol, {k: v for k, v in out.items() if k != "top"}); [print("  ", t) for t in top[:10]]
