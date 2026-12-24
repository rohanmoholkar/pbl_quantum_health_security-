# Research code

Everything the paper reports is produced here. Settings and seeds are in [`config.json`](config.json); output goes to [`../results`](../results).

| Folder or file | Purpose | Kind of result |
|---|---|---|
| [`qkd/`](qkd) | Decoy-state BB84 key rates with finite-key limits | Simulated |
| [`pqc/`](pqc) | Timings and sizes of ML-KEM, ML-DSA, SLH-DSA, RSA and elliptic curves | Measured |
| [`adaptive/`](adaptive) | Hybrid protocol, TLS handshakes, key-reservation policies | Measured, simulated |
| [`architecture/`](architecture) | Classical, post-quantum, QKD-only and hybrid designs compared | Measured, calculated |
| [`chain/`](chain) | Tests and gas costs of the consent contracts | Measured |
| [`ids/`](ids) | Intrusion detection: splits, unseen attacks, evasion, explanations | Measured |
| `paper_numbers.py`, `figures.py` | Write every number, table and figure of the papers | – |
| `verify.py`, `verify_references.py` | Check papers against results, and references against registries | – |
| `build_demo.py`, `readme_figures.py` | Rebuild the web demo's files and the README charts | – |
| `legacy_reproduction.py` | Repeat the project's original detection experiment | Measured |

Run everything with `make research` and check it with `make verify` from the repository root.
