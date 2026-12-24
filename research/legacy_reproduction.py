"""Re-run the ORIGINAL (pre-audit) CICIDS2017 protocol to see what it really yields.

Same steps, order, seeds and hyper-parameters as simulations/cicids2017_training.py:
stratified 500k sample -> StandardScaler fitted on ALL sampled rows -> 80/20 random
split -> fit. No de-duplication. Kept so that the audit can quote reproduced values
next to the published ones. It is NOT a recommended protocol.

Usage: python research/legacy_reproduction.py {rf|mlp}
"""
import glob, json, os, sys, time
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import average_precision_score, confusion_matrix, f1_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import LabelEncoder, StandardScaler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RESULTS = f"{ROOT}/results"
which = sys.argv[1]
files = sorted(glob.glob(f"{ROOT}/datasets/cicids2017/machine_learning/*.parquet"))
df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
df.columns = df.columns.str.strip()
raw = df["Label"].astype(str).str.strip().to_numpy()
X = df.drop(columns="Label").apply(pd.to_numeric, errors="coerce")
X = X.replace([np.inf, -np.inf], np.nan).fillna(0).to_numpy(np.float64)
yb = (raw != "BENIGN").astype(int)
ym = LabelEncoder().fit_transform(raw)
X, _, yb, _, ym, _ = train_test_split(X, yb, ym, train_size=500_000, stratify=yb, random_state=42)
X = StandardScaler().fit_transform(X)
Xtr, Xte, ytr, yte, _, _ = train_test_split(X, yb, ym, test_size=0.2, random_state=42, stratify=yb)
# leakage: share of test rows whose exact feature vector also occurs in training
tr_h = pd.util.hash_pandas_object(pd.DataFrame(Xtr), index=False)
te_h = pd.util.hash_pandas_object(pd.DataFrame(Xte), index=False)
leak = float(te_h.isin(set(tr_h)).mean())
leak_attack = float(te_h[yte == 1].isin(set(tr_h)).mean())
if which == "rf":
    m = RandomForestClassifier(n_estimators=100, max_depth=20, random_state=42, n_jobs=4)
else:
    m = MLPClassifier((128, 64, 32), max_iter=300, alpha=0.001, random_state=42,
                      early_stopping=True, validation_fraction=0.1)
t = time.time(); m.fit(Xtr, ytr); fit_s = time.time() - t
p = m.predict_proba(Xte)[:, 1]; yh = (p >= 0.5).astype(int)
tn, fp, fn, tp = map(int, confusion_matrix(yte, yh).ravel())
out = dict(model=which, n_train=len(ytr), n_test=len(yte), tn=tn, fp=fp, fn=fn, tp=tp,
           accuracy=(tp+tn)/len(yte), precision=tp/(tp+fp), recall=tp/(tp+fn),
           f1=2*tp/(2*tp+fp+fn), macro_f1=float(f1_score(yte, yh, average="macro")),
           roc_auc=float(roc_auc_score(yte, p)), pr_auc=float(average_precision_score(yte, p)),
           fpr=fp/(fp+tn), fnr=fn/(fn+tp),
           test_rows_with_exact_duplicate_in_train=leak,
           test_attack_rows_with_exact_duplicate_in_train=leak_attack, fit_seconds=fit_s)
os.makedirs(f"{RESULTS}/legacy", exist_ok=True)
json.dump(out, open(f"{RESULTS}/legacy/{which}.json", "w"), indent=2)
print(json.dumps(out, indent=2))
