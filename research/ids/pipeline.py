"""Leakage-controlled IDS evaluation shared by all experiments.

Protocols
  orig_random   original CICIDS2017, duplicates kept, random split, port kept   (what the old paper did)
  orig_dedup    original CICIDS2017, de-duplicated, random split, no port
  impr_random   corrected CICIDS2017 (Liu et al. 2022), de-duplicated, random split
  impr_time     corrected CICIDS2017, de-duplicated, first 70% of every (day,label) -> train, rest -> test
  iomt_random   CICIoMT2024 (IoT-PRISM), random split
  iomt_time     CICIoMT2024 (IoT-PRISM), the release's blocked-in-time split

Everything that is fitted (imputer, scaler, model, threshold) sees training rows only.
Rows are capped per class for tractability; test metrics are re-weighted by the inverse sampling
fraction, so they estimate the metric on the complete test partition.
"""
import os, sys, time, warnings
import numpy as np, pandas as pd
from sklearn.ensemble import ExtraTreesClassifier, IsolationForest, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, balanced_accuracy_score, confusion_matrix, f1_score,
                             matthews_corrcoef, precision_recall_fscore_support, roc_auc_score, roc_curve)
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CFG, RESULTS, ROOT
warnings.filterwarnings("ignore")

CACHE = f"{ROOT}/datasets/cache"
JOBS = int(os.environ.get("IDS_JOBS", "3"))
META = {"capture", "label", "split", "minute", "sample_weight", "history_incomplete", "day", "ts", "label_raw"}
CAP_TRAIN, CAP_TEST = CFG["ids"]["cap_train"], CFG["ids"]["cap_test"]
SUPERVISED = ["LogReg", "RandomForest", "ExtraTrees", "XGBoost", "MLP"]


def load(protocol):
    """Return (frame, feature list, boolean train mask, boolean test mask); random masks use the config seed."""
    ds = {"orig": "original", "impr": "improved", "iomt": "iomt"}[protocol.split("_")[0]]
    df = pd.read_parquet(f"{CACHE}/{ds}.parquet")
    feats = [c for c in df.columns if c not in META]
    rng = np.random.default_rng(CFG["seed"])
    if ds == "iomt":
        df = df[df.history_incomplete == 0].reset_index(drop=True)
    if protocol != "orig_random":
        feats = [c for c in feats if c not in ("Destination Port", "Dst Port", "Fwd Header Length_duplicated_0")]
        if ds != "iomt":
            h = pd.util.hash_pandas_object(df[feats], index=False)
            df = df[~h.duplicated().to_numpy()].reset_index(drop=True)
    nun = df[feats].iloc[:: max(len(df) // 200_000, 1)].nunique(dropna=False)
    feats = [c for c in feats if nun[c] > 1 or df[c].nunique(dropna=False) > 1]
    if protocol.endswith("random") or protocol == "orig_dedup":
        tr = rng.random(len(df)) < 0.7
        te = ~tr
    elif protocol == "iomt_time":
        tr, te = (df.split == "train").to_numpy(), (df.split == "test").to_numpy()
    else:
        df = df.sort_values("ts", kind="stable").reset_index(drop=True)
        g = df.groupby(["day", "label"]).cumcount() / df.groupby(["day", "label"]).label.transform("size")
        tr = (g < 0.7).to_numpy(); te = ~tr
    return df, feats, tr, te


def capped(idx, labels, cap, rng):
    """Sample at most cap rows per class; return indices and inverse-probability weights."""
    out, w = [], []
    for c in np.unique(labels[idx]):
        i = idx[labels[idx] == c]
        k = min(len(i), cap["benign"] if c == "BENIGN" else cap["attack"])
        out.append(rng.choice(i, k, replace=False)); w.append(np.full(k, len(i) / k))
    out, w = np.concatenate(out), np.concatenate(w)
    p = rng.permutation(len(out))
    return out[p], w[p]


def signed_log(X):
    X = np.nan_to_num(np.asarray(X, np.float64), nan=0.0, posinf=0.0, neginf=0.0)
    return np.sign(X) * np.log1p(np.abs(X))


def make(name, seed, jobs=JOBS):
    if name == "LogReg":
        return make_pipeline(FunctionTransformer(signed_log), StandardScaler(), LogisticRegression(max_iter=150, C=1.0))
    if name == "MLP":
        return make_pipeline(FunctionTransformer(signed_log), StandardScaler(),
                             MLPClassifier((128, 64), early_stopping=True, max_iter=25, batch_size=512, random_state=seed))
    if name == "RandomForest":
        return RandomForestClassifier(100, max_depth=25, n_jobs=jobs, random_state=seed)
    if name == "ExtraTrees":
        return ExtraTreesClassifier(100, max_depth=25, n_jobs=jobs, random_state=seed)
    if name == "XGBoost":
        import xgboost as xgb
        return xgb.XGBClassifier(n_estimators=60, max_depth=7, learning_rate=0.25, subsample=0.8, colsample_bytree=0.5,
                                 tree_method="hist", max_bin=128, n_jobs=jobs, random_state=seed, verbosity=0)
    if name == "IsolationForest":
        return IsolationForest(n_estimators=200, max_samples=4096, n_jobs=jobs, random_state=seed)
    raise KeyError(name)


def binary_metrics(y, s, thr, w):
    yh = (s >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, yh, labels=[0, 1], sample_weight=w).ravel()
    P, R, F, _ = precision_recall_fscore_support(y, yh, labels=[0, 1], sample_weight=w, zero_division=0)
    return dict(threshold=float(thr), accuracy=(tp + tn) / (tp + tn + fp + fn), precision=P[1], recall=R[1], f1=F[1],
                macro_precision=P.mean(), macro_recall=R.mean(), macro_f1=F.mean(),
                weighted_f1=f1_score(y, yh, average="weighted", sample_weight=w),
                balanced_accuracy=balanced_accuracy_score(y, yh, sample_weight=w),
                mcc=matthews_corrcoef(y, yh, sample_weight=w), fpr=fp / max(fp + tn, 1e-9), fnr=fn / max(fn + tp, 1e-9),
                roc_auc=roc_auc_score(y, s, sample_weight=w), pr_auc=average_precision_score(y, s, sample_weight=w),
                tn=tn, fp=fp, fn=fn, tp=tp)


def tpr_at_fpr(y, s, w, target):
    f, t, _ = roc_curve(y, s, sample_weight=w, drop_intermediate=False)
    return float(t[np.searchsorted(f, target, side="right") - 1])


def attack_score(model, name, X, classes=None):
    if name == "IsolationForest":
        return -model.score_samples(np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0))
    p = model.predict_proba(X)
    return 1 - p[:, list(classes).index("BENIGN")]


def fit(name, seed, Xtr, ltr):
    """Fit a multi-class model (IsolationForest: benign rows only). Returns model, class names, seconds."""
    classes, codes = np.unique(ltr, return_inverse=True)
    m = make(name, seed)
    t = time.time()
    if name == "IsolationForest":
        m.fit(np.nan_to_num(Xtr[ltr == "BENIGN"], nan=0.0, posinf=0.0, neginf=0.0))
    else:
        X = Xtr if name in ("XGBoost", "LogReg", "MLP") else np.nan_to_num(Xtr, nan=0.0, posinf=0.0, neginf=0.0)
        m.fit(X, codes)
    return m, classes, time.time() - t


def prep(name, X):
    return X if name in ("XGBoost", "LogReg", "MLP") else np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)
