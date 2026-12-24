# Experimental methodology

## Reproduce

```bash
make setup      # two Python environments (the contract tools need their own)
make data       # download, verify by SHA-256 and convert the datasets
make research   # all experiments, then tables, figures and paper
make verify     # seven consistency checks, about 30 s
```

Needs Python 3.12, a C compiler, OpenSSL 3.5 or later, and `tectonic`. All parameters and seeds are in `research/config.json`. Each JSON result stores time, machine, package versions and the hash of the configuration. The recorded git commit is the parent of the commit that added the file.

Measured on an Apple M4 (10 cores, 16 GB), macOS, OpenSSL 4.1.1, Python 3.12.13, scikit-learn 1.10.0, XGBoost 3.5.0.

## Kinds of evidence

| Kind | Applies to |
|---|---|
| **Measured** | Cryptographic timings and sizes, protocol and TLS handshakes (both ends in one process), detector metrics, gas |
| **Calculated** | Record retrieval time: measured CPU and bytes plus an explicit network model |
| **Simulated** | QKD rates, key store, policies, outages |
| **Design only** | ABDM gateways, FHIR, login, ledger network |

## Experiments

| Topic | Script | Method |
|---|---|---|
| QKD supply | `research/qkd/` | Ma et al. 2005 (asymptotic), Lim et al. 2014 (finite key). Checked against the GYS distances. Sweeps of loss, efficiency, dark counts and block size; joint random variation; detector dead time |
| Primitives | `research/pqc/` | C program on the OpenSSL API. Five processes, ten batches each, performance cores requested. Median of process medians with the process range. Sizes compared with FIPS 203–205. The sum of primitives must match the measured handshake (ratio 0.95) |
| Protocol | `research/adaptive/protocol.py` | HKDF-SHA384 over length-prefixed keys, bound to a signed transcript. Nine tests: agreement, downgrade, class change, component change, replay |
| TLS 1.3 | `research/adaptive/run_tls.py` | Handshakes in memory; network time calculated |
| Policies | `research/adaptive/simulate.py` | 7 days in 20 s steps, 30 repetitions, same arrivals and outages for all policies, so differences are paired |
| Architectures | `research/architecture/compare.py` | Classical, PQC only, QKD only, hybrid, hybrid in fallback |
| Contracts | `research/chain/run_chain.py` | Each documented rule is a test with an expected result; gas on a local EVM |
| Detection | `research/ids/evaluate.py` | See below |
| Unseen attacks | `research/ids/unseen.py` | One attack family is removed from training, then tested |
| Evasion | `research/ids/adversarial.py`, `adversarial_control.py` | The attacker may pad, slow down or add its own packets. Dependent features are recomputed. Up to 40 score queries. The control applies the same changes to benign flows |
| Explanations | `research/ids/explain.py` | Exact TreeSHAP on test data, rank agreement across seeds, and a test that removes the top features |

## Rules for the detection experiments

1. Exact duplicates are removed before splitting.
2. The main split follows time: the first 70% of each day and class trains, the rest tests. CICIoMT2024 uses its published time blocks.
3. Scaling, thresholds and tuning use training rows only.
4. Rows per class are capped for speed. Test metrics are weighted back to the full test partition.
5. Five seeds; 95% t-intervals. They cover sampling and training, not differences between networks.
6. The random split with duplicates is also reported, to show what it hides.

## Data

| Data | Rows | Source |
|---|---|---|
| CICIDS2017, original | 2,830,743 (308,381 exact duplicates) | In the repository |
| CICIDS2017, corrected | 2,099,976 | [Liu et al.](https://intrusion-detection.distrinet-research.be/CNS2022/) |
| CICIoMT2024, rebuilt, release 1.3 | 2,177,296 with 209 features | [Zenodo](https://zenodo.org/records/24382005) |

SHA-256 values are in `results/ids/data_*.json`. The raw files (594 MB) are not in the repository. The official CICIoMT2024 download asks for personal details, so the openly licensed rebuild was used.

## Literature search

General web search (which led to IEEE Xplore, ACM, MDPI, Nature and Springer pages), arXiv, Crossref, DataCite, NIST, IETF, ETSI and the Press Information Bureau, December 2026. Terms combined QKD, post-quantum, hybrid, key allocation, quality of service, reservation, health record, ABDM, intrusion detection, adversarial and medical IoT. For paywalled papers only the abstract or the bibliographic record was read; `LITERATURE_REVIEW.md` marks this for each source. This was not a systematic review with a screening protocol.
