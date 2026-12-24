"""Combine per-seed partial results (results/ids/parts/) into one JSON (mean, SD) and one CSV per table.

python merge_parts.py {adversarial|control|unseen_impr_time|unseen_iomt_time}
"""
import glob, json, os, sys
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CFG, ROOT, save_json

U = dict(unseen=["held_out", "model"], poisoning=["model", "flip_fraction"], ablation=["dropped"])
JOBS = {"adversarial": ("adv_*", "adversarial", dict(rows=["model", "defence", "level"], clean=["model", "defence"], noise=["model", "sigma"], pgd=["eps"], fam=["model", "cls"])),
        "control": ("ctl_*", "adversarial_control", dict(rows=["model", "defence", "level"])),
        "unseen_impr_time": ("unseen_impr_time_*", "unseen_impr_time", U), "unseen_iomt_time": ("unseen_iomt_time_*", "unseen_iomt_time", U)}
pat, name, tables = JOBS[sys.argv[1]]
parts = [json.load(open(f)) for f in sorted(glob.glob(f"{ROOT}/results/ids/parts/{pat}.json"))]
parts = [dict(rows=p) if isinstance(p, list) else p for p in parts]
out, seeds = {}, set()
for k, by in tables.items():
    d = pd.DataFrame([r for p in parts for r in p[k]])
    if d.empty: out[k] = None; continue
    seeds |= set(d.seed); g = d.groupby(by, sort=False)
    assert (g.seed.nunique() <= len(CFG["seeds"])).all() and not d.duplicated(by + ["seed"]).any(), "a seed was counted twice"
    out[k] = g.mean(numeric_only=True).drop(columns="seed").join(g.std(numeric_only=True).drop(columns="seed").add_suffix("_sd")).reset_index().to_dict("records")
    d.to_csv(f"{ROOT}/results/ids/{name}_{k}.csv", index=False)
assert seeds == set(CFG["seeds"]), f"missing seeds: {set(CFG['seeds']) - seeds}"
save_json(f"ids/{name}.json", dict(protocol="iomt_time" if "iomt" in name else "impr_time", seeds=sorted(seeds), queries_per_flow=CFG["ids"]["evasion_queries"] if "adv" in name else None, **out))
print("merged", name, {k: len(v) if v else 0 for k, v in out.items()})
