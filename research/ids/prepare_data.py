"""Download, verify (SHA-256) and convert the three IDS datasets to typed parquet.

  python prepare_data.py iomt      CICIoMT2024 rebuilt from packet captures (IoT-PRISM v1.3, CC BY 4.0)
  python prepare_data.py improved  CICIDS2017 with corrected flows/labels (Liu et al., IEEE CNS 2022)
  python prepare_data.py original  CICIDS2017 as shipped in this repository

Raw downloads and caches live in datasets/{raw,cache}/ (git-ignored). Members are read directly
from the zip archives; nothing is executed or extracted from them.
"""
import glob, io, os, sys, urllib.request, zipfile
import numpy as np, pandas as pd, pyarrow as pa, pyarrow.csv as pacsv
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import ROOT, save_json, sha256

RAW, CACHE = f"{ROOT}/datasets/raw", f"{ROOT}/datasets/cache"
SRC = {
    "iomt": ("https://zenodo.org/api/records/24382005/files/ciciomt2024_v13.zip/content", "ciciomt2024_v13.zip",
             "28709108a2fe463e982534207d1435b0ca2b227cc8d949c5ae0490f12aee0d23"),
    "improved": ("https://intrusion-detection.distrinet-research.be/CNS2022/Datasets/CICIDS2017_improved.zip",
                 "CICIDS2017_improved.zip", "97fdb91d339e2d8cf5627f981b831e5e7e400b981c58181c451a38fd03c48883"),
}
# constant within a testbed capture or able to identify hosts/ports -> never features
IOMT_KEEP = ["capture", "label", "split", "minute", "sample_weight", "history_incomplete"]
IMPROVED_DROP = ["id", "Flow ID", "Src IP", "Src Port", "Dst IP", "Timestamp", "Label", "Attempted Category"]


def fetch(key):
    url, name, digest = SRC[key]
    os.makedirs(RAW, exist_ok=True)
    path = f"{RAW}/{name}"
    if not os.path.exists(path):
        print("downloading", url); urllib.request.urlretrieve(url, path)
    got = sha256(path)
    if got != digest:
        raise SystemExit(f"checksum mismatch for {name}: {got}")
    return path, digest


def iomt():
    import json
    path, digest = fetch("iomt")
    spec = json.load(open(f"{ROOT}/research/ids/iot_prism_features_v13.json"))["columns"]
    feats = [c for c, v in spec.items() if v["role"] == "feature"]
    parts = []
    with zipfile.ZipFile(path) as z:
        for n in sorted(z.namelist()):
            if ".flows" not in n:
                continue
            # some columns are entirely empty in some captures, so types are fixed up front
            parts.append(pacsv.read_csv(
                pa.CompressedInputStream(io.BytesIO(z.read(n)), "gzip"),
                convert_options=pacsv.ConvertOptions(include_columns=IOMT_KEEP + feats,
                                                     column_types={c: pa.float32() for c in feats})))
    df = pa.concat_tables(parts, promote_options="permissive").to_pandas()
    return df, feats, [], digest


def improved():
    path, digest = fetch("improved")
    parts = []
    with zipfile.ZipFile(path) as z:
        for day in ("monday", "tuesday", "wednesday", "thursday", "friday"):
            d = pacsv.read_csv(io.BytesIO(z.read(f"{day}.csv"))).to_pandas()
            d["day"] = day
            parts.append(d)
    df = pd.concat(parts, ignore_index=True)
    df["ts"] = pd.to_datetime(df["Timestamp"]).astype("int64") // 1000
    df["label_raw"] = df["Label"].astype(str)
    # Liu et al. mark flows of an attack that carried no malicious payload as "Attempted"; as in
    # their benchmark these count as benign here. Kept in label_raw for sensitivity checks.
    df["label"] = np.where(df["label_raw"].str.contains("Attempted"), "BENIGN", df["label_raw"])
    feats = [c for c in df.columns if c not in IMPROVED_DROP + ["day", "ts", "label", "label_raw"]]
    df = df[["day", "ts", "label", "label_raw"] + feats]
    df[feats] = df[feats].replace([np.inf, -np.inf], np.nan).astype("float32")
    return df, feats, [], digest


def original():
    parts, dig = [], {}
    for i, f in enumerate(sorted(glob.glob(f"{ROOT}/datasets/cicids2017/machine_learning/*.parquet"))):
        d = pd.read_parquet(f); d.columns = d.columns.str.strip(); d["day"] = os.path.basename(f).split(".")[0]
        dig[os.path.basename(f)] = sha256(f); parts.append(d)
    df = pd.concat(parts, ignore_index=True)
    df["label"] = df.pop("Label").astype(str).str.strip().str.replace("\ufffd", "-")
    feats = [c for c in df.columns if c not in ("day", "label")]
    # exact duplicates are counted in float64, before the cache is rounded to float32
    dup64 = {"duplicate_rows_float64_incl_label": int(df[feats + ["label"]].duplicated().sum()),
             "duplicate_feature_rows_float64": int(df[feats].duplicated().sum())}
    df[feats] = df[feats].replace([np.inf, -np.inf], np.nan).astype("float32")
    df.attrs["extra"] = dup64
    return df, feats, [], dig


if __name__ == "__main__":
    key = sys.argv[1]
    df, feats, cats, digest = {"iomt": iomt, "improved": improved, "original": original}[key]()
    os.makedirs(CACHE, exist_ok=True)
    extra = df.attrs.pop("extra", {})
    df.to_parquet(f"{CACHE}/{key}.parquet", index=False)
    h = pd.util.hash_pandas_object(df[feats], index=False)
    y = df["label"] != "BENIGN"
    const = [c for c in feats if df[c].nunique(dropna=False) <= 1]
    save_json(f"ids/data_{key}.json", {
        "dataset": key, "rows": len(df), "features": len(feats), "categorical": cats, "sha256": digest,
        "constant_features": const, **extra, "nan_cells": int(df[feats].isna().sum().sum()),
        "duplicate_feature_rows": int(h.duplicated().sum()), "attack_rows": int(y.sum()),
        "feature_vectors_with_conflicting_binary_label": int((pd.DataFrame({"h": h, "y": y}).groupby("h").y.nunique() > 1).sum()),
        "labels": df["label"].value_counts().to_dict(),
        **({"splits": df["split"].value_counts().to_dict()} if key == "iomt" else {}),
        **({"attempted_relabelled_benign": int(df.label_raw.str.contains("Attempted").sum())} if key == "improved" else {}),
    })
    print(key, df.shape, "dup", int(h.duplicated().sum()), "const", len(const), "cats", cats)
