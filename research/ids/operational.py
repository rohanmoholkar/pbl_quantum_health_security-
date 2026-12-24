"""What the measured error rates mean for a security team: precision and daily false alerts at low attack prevalence (Bayes' rule).

Prevalence and flow volume are ASSUMPTIONS; recall and FPR are the measured test values of the time-ordered splits.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import load_json, save_json
FLOWS = 1_000_000; rows = []
for p in ("impr_time", "iomt_time"):
    s = load_json(f"ids/eval_{p}.json")["summary"]
    for m in ("XGBoost", "RandomForest", "MLP", "LogReg"):
        for op, r, f in (("default", "recall", "fpr"), ("0.1% target", "lowfpr_recall", "lowfpr_fpr")):
            tpr, fpr = s[m][r]["mean"], s[m][f]["mean"]
            for pi in (1e-2, 1e-3, 1e-4):
                rows.append(dict(protocol=p, model=m, operating_point=op, recall=tpr, fpr=fpr, prevalence=pi, precision=tpr * pi / (tpr * pi + fpr * (1 - pi)),
                                 false_alerts_per_day=fpr * (1 - pi) * FLOWS, missed_attack_flows_per_day=(1 - tpr) * pi * FLOWS))
save_json("ids/operational.json", dict(kind="arithmetic on measured rates; prevalence and volume assumed", flows_per_day=FLOWS, rows=rows))
for r in rows:
    if r["model"] == "XGBoost": print({k: round(v, 5) if isinstance(v, float) else v for k, v in r.items()})
