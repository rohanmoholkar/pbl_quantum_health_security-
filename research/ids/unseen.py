"""Leave-one-attack-family-out: can the detector flag a family it never saw?   python unseen.py {impr_time|iomt_time} <seed>
Also drops feature groups (ablation) and simulates label-flip poisoning. Binary models, time-ordered splits.
Combine the seeds with   python merge_parts.py unseen_impr_time | unseen_iomt_time"""
import json, sys
from pipeline import *

protocol, seeds = sys.argv[1], [int(x) for x in sys.argv[2:]] or CFG["seeds"]
FAM = {"impr_time": {"DoS": ["DoS ", "Heartbleed"], "DDoS": ["DDoS"], "PortScan": ["Portscan", "Infiltration - Portscan"],
                     "BruteForce": ["FTP-Patator", "SSH-Patator"], "Botnet": ["Botnet"], "WebAttack": ["Web Attack"]},
       "iomt_time": {"DoS": ["DoS-"], "DDoS": ["DDoS-"], "Recon": ["Recon"], "MQTT": ["MQTT"], "ARP spoofing": ["ARP"]}}[protocol]
df, feats, trm, tem = load(protocol)
lab = df.label.astype(str).to_numpy()
fam = np.full(len(lab), "BENIGN", object)
for f, pre in FAM.items():
    fam[[l in pre or any(l.startswith(p) for p in pre) for l in lab]] = f
fam[(fam == "BENIGN") & (lab != "BENIGN")] = "other"
itr, ite = np.flatnonzero(trm), np.flatnonzero(tem)
MODELS = ["LogReg", "RandomForest", "XGBoost", "MLP", "IsolationForest"]


def fit_bin(name, seed, X, y):
    m = make(name, seed)
    X = np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0) if name != "XGBoost" else X
    return m.fit(X[y == 0]) if name == "IsolationForest" else m.fit(X, y)


def score(name, m, X):
    X = np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0) if name != "XGBoost" else X
    return -m.score_samples(X) if name == "IsolationForest" else m.predict_proba(X)[:, 1]


rows, abl, poi = [], [], []
GROUPS = {"timing": ["IAT", "Duration", "Active", "Idle", "/s", "Time"], "size": ["Length", "Size", "Bytes", "Segment"],
          "flags": ["Flag"], "window/header": ["Win", "Header", "Seg Size Min"]}
for seed in seeds:
    rng = np.random.default_rng(seed)
    a, _ = capped(itr, lab, dict(benign=30_000, attack=2_500), rng)
    b, w = capped(ite, lab, dict(benign=50_000, attack=2_500), rng)
    nv = len(a) // 7; val, a = a[:nv], a[nv:]
    Xa, Xv, Xb = (df[feats].iloc[i].to_numpy(np.float32) for i in (a, val, b))
    vb = lab[val] == "BENIGN"; tb = lab[b] == "BENIGN"
    for held in FAM:
        k = fam[a] != held; te = fam[b] == held
        for name in MODELS:
            m = fit_bin(name, seed, Xa[k], (lab[a][k] != "BENIGN").astype(int))
            thr = float(np.quantile(score(name, m, Xv[vb]), 1 - 0.01, method="higher")) + 1e-9
            s = score(name, m, Xb)
            yy = np.r_[np.zeros(tb.sum()), np.ones(te.sum())]
            rows.append(dict(held_out=held, model=name, seed=seed, n_test=int(np.isin(ite, ite[fam[ite] == held]).sum()),
                             recall_thr05=float((s[te] >= .5).mean()) if name != "IsolationForest" else np.nan,
                             recall_at_1pct_val_fpr=float((s[te] >= thr).mean()), realised_fpr=float(np.average(s[tb] >= thr, weights=w[tb])),
                             roc_auc=float(roc_auc_score(yy, np.r_[s[tb], s[te]]))))
    y, yb = (lab[a] != "BENIGN").astype(int), (~tb).astype(int)
    for frac in (0, .01, .05, .1, .2, .4):                 # attacker relabels a share of training attacks as benign
        yp = y.copy(); att = np.flatnonzero(y); yp[rng.choice(att, int(frac * len(att)), replace=False)] = 0
        for name in ("RandomForest", "XGBoost"):
            r = binary_metrics(yb, score(name, fit_bin(name, seed, Xa, yp), Xb), .5, w)
            poi.append(dict(flip_fraction=frac, model=name, seed=seed, recall=r["recall"], fpr=r["fpr"], f1=r["f1"]))
    if protocol == "impr_time":
        for g, keys in {"none": [], **GROUPS}.items():
            keep = [i for i, c in enumerate(feats) if not any(x in c for x in keys)]
            r = binary_metrics(yb, score("XGBoost", fit_bin("XGBoost", seed, Xa[:, keep], y), Xb[:, keep]), .5, w)
            abl.append(dict(dropped=g, seed=seed, n_features=len(keep), f1=r["f1"], recall=r["recall"], fpr=r["fpr"]))
    print(protocol, "seed", seed, "done", flush=True)
os.makedirs(f"{ROOT}/results/ids/parts", exist_ok=True)
json.dump(dict(unseen=rows, poisoning=poi, ablation=abl), open(f"{ROOT}/results/ids/parts/unseen_{protocol}_{'_'.join(map(str, seeds))}.json", "w"), default=float)
