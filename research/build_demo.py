"""Rebuild the files used by the web demo (app.py): test labels and Random Forest.

simulations/cicids2017_training.py originally saved the LAST rows of the unshuffled data
as labels for a SHUFFLED test set, so the demo showed a wrong "ground truth". This script
repeats the original split, proves that it reproduces the shipped X_test_sample.npy and
y_test_sample.npy, and only then writes the matching labels (--write).

The shipped model was pickled with scikit-learn 1.9.1 and cannot be loaded by 1.10. It is
refitted here with the original data, split, seed and hyper-parameters. This is the
ORIGINAL protocol (random split, duplicates kept): good enough for a demo, not evidence.
"""
import glob, os, sys
import joblib
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = f"{ROOT}/datasets/cicids2017"
files = sorted(glob.glob(f"{D}/machine_learning/*.parquet"))
df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
df.columns = df.columns.str.strip()
raw = df["Label"].astype(str).str.strip().to_numpy()
X = df.drop(columns="Label").apply(pd.to_numeric, errors="coerce")
X = X.replace([np.inf, -np.inf], np.nan).fillna(0).to_numpy(np.float64)
yb = (raw != "BENIGN").astype(int)
le = LabelEncoder(); ym = le.fit_transform(raw)
X, _, yb, _, ym, _ = train_test_split(X, yb, ym, train_size=500_000, stratify=yb, random_state=42)
sc = StandardScaler(); X = sc.fit_transform(X)
Xtr, Xte, ytr, yte, _, mte = train_test_split(X, yb, ym, test_size=0.2, random_state=42, stratify=yb)
Xs, ys = np.load(f"{D}/X_test_sample.npy"), np.load(f"{D}/y_test_sample.npy")
old = np.load(f"{D}/y_test_labels.npy", allow_pickle=True).astype(str)
n = len(Xs)
same_x = Xte.shape[1] == Xs.shape[1] and np.allclose(Xte[:n], Xs, atol=1e-6)
same_y = np.array_equal(yte[:n], ys)
new = le.inverse_transform(mte[:n]).astype(object)
print("features reproduced:", same_x, "| binary labels reproduced:", same_y)
print("old labels agree with binary truth: %.4f" % np.mean((old != "BENIGN") == (ys == 1)))
print("new labels agree with binary truth: %.4f" % np.mean((new.astype(str) != "BENIGN") == (ys == 1)))
if "--write" in sys.argv:
    if not (same_x and same_y):
        sys.exit("split not reproduced; nothing written")
    np.save(f"{D}/y_test_labels.npy", new)
    rf = RandomForestClassifier(n_estimators=100, max_depth=20, random_state=42, n_jobs=4).fit(Xtr, ytr)
    print("demo model accuracy on the original random split: %.5f" % rf.score(Xte, yte))
    for obj, name in ((rf, "rf_model"), (sc, "scaler"), (le, "label_encoder")):
        joblib.dump(obj, f"{ROOT}/models/cicids_{name}.pkl", compress=3)
    print("written")
