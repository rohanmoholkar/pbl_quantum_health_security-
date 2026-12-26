# Original scripts

The first version of the project, kept for history. **Results from these scripts are not used in the papers.** The [audit](../docs/RESEARCH_AUDIT.md) explains what was wrong.

| Script | Problem | Replaced by |
|---|---|---|
| `qkd_model.py` | Assumes a constant 3% error rate | [`research/qkd`](../research/qkd) |
| `pqc_compare.py` | Plots typed-in constants, not measurements | [`research/pqc`](../research/pqc) |
| `cicids2017_training.py` | Random split with duplicate rows | [`research/ids`](../research/ids) |
| `adversarial_robustness.py` | Noise creates impossible traffic | [`research/ids/evasion.py`](../research/ids/evasion.py) |
| `hybrid_crypto_demo.py` | Illustration without real cryptography | [`research/adaptive/protocol.py`](../research/adaptive/protocol.py) |
| `blockchain_ehr_demo.py` | In-memory chain without signatures | [`research/chain`](../research/chain) |
| `ai_demo_interactive.py` | Invents random feature values and prints blocking that never happens | [`app.py`](../app.py), which replays recorded flows |
| `ai_intrusion_detection.py`, `advanced_ai_intrusion_detection.py` | Use traffic from 1999 | [`research/ids`](../research/ids) |

Run them from the repository root, for example `python simulations/qkd_model.py`.
