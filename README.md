# Quantum-Secured ABDM-Compatible Digital Health Identity System (PBL-3)

A research prototype of a consent-aware health-record exchange for India that combines post-quantum cryptography (ML-KEM, ML-DSA), simulated quantum key distribution (QKD), a consent ledger and machine-learning intrusion detection.

> **Status.** Prototype for research. It is not connected to ABDM, not certified, uses no patient data and no QKD hardware. QKD results are simulated; cryptography, protocol, contracts and detectors are measured on one computer.

## Main results

| Question | Result | Kind |
|---|---|---|
| Who should get scarce QKD keys? | At twice the supply of a 100 km link, reserving keys raises coverage of sensitive sessions from 48.1% to 98.3%. A large fixed reserve is as good as an adaptive one for them | Simulated |
| What does the hybrid cost? | 727 µs and 9,083 bytes per session, against 675 µs and 8,988 bytes for post-quantum only | Measured |
| How far does QKD reach? | 158 km with decoy states for our parameters, 108–258 km depending on dark counts | Simulated |
| How good is intrusion detection? | F1 above 0.99 on known attacks, but recall as low as 0% on attack families missing from training | Measured |

Reproduce with `make setup`, `make data`, `make research`; check with `make verify` (about 30 s).

| Document | Content |
|---|---|
| [Research audit](docs/RESEARCH_AUDIT.md) | Every original claim checked, old and new values, contribution, ABDM review |
| [Literature review](docs/LITERATURE_REVIEW.md) | 71 verified sources |
| [Methodology](docs/EXPERIMENTAL_METHODOLOGY.md) | How to repeat everything |
| [Validation](docs/RESULTS_VALIDATION.md) | What was repeated and how closely it agreed |
| [Limitations](docs/RESEARCH_LIMITATIONS.md) | What the results do not show |
| [Review](docs/FINAL_REVIEW.md) | Three critical reviews of the current paper |

## Architecture (design)

```
PATIENT / ABHA ID
  → CONSENT MANAGER (purpose + dept + duration + record scope)
    → Hospital APIs (RBAC + ABAC + Zero Trust)
      → Hybrid Crypto Layer (QKD BB84 + ML-KEM-768)
        → AES-256-GCM encrypted EHR
          → Off-chain encrypted storage (IPFS)
          → Blockchain audit / hash / consent layer
      → AI Security (RF + MLP + SHAP explainability)
        → Adversarial robustness evaluation

+ Key rotation / revocation lifecycle
+ QKD outage → ML-KEM fallback
+ Emergency break-glass access
```

## Four Security Layers

| Layer | Technology | Role |
|---|---|---|
| 1. QKD | Decoy-state BB84, finite key (simulated) | Extra key for sensitive sessions |
| 2. PQC | ML-KEM (FIPS 203), ML-DSA (FIPS 204), SLH-DSA (FIPS 205) | Key establishment and signatures in every session |
| 3. Ledger | Solidity (`HealthIdentityV2.sol`) | Consent rules, emergency access, key rotation, audit events; salted commitments only |
| 4. Intrusion detection | Six models; corrected CICIDS2017 and CICIoMT2024 | Advisory alerts, SHAP analysis |

## Installation

```bash
pip install -r requirements.txt
```

## Original scripts (kept for history)

The scripts in `simulations/` are the first version of the project. Several contain errors that the audit describes; their results are **not** used in the paper. Use `research/` instead.

### 1. QKD Feasibility Model
Superseded by `research/qkd/`. Assumes a constant error rate:
```bash
python simulations/qkd_model.py
```

### 2. PQC Benchmark (Expanded)
Superseded by `research/pqc/`. Plots typed-in constants, not measurements:
```bash
python simulations/pqc_compare.py
```

### 3. CICIDS2017 Training Pipeline (Expanded Metrics)
Superseded by `research/ids/`. Uses a random split with duplicates; still the source of the demo model:
```bash
python simulations/cicids2017_training.py
```

### 4. Adversarial Robustness Evaluation
Superseded by `research/ids/evasion.py`. Adds unconstrained noise:
```bash
python simulations/adversarial_robustness.py
```

### 5. Blockchain EHR Demo (ABDM-Compatible)
In-memory illustration without signatures. Contract tests are in `research/chain/`:
```bash
python simulations/blockchain_ehr_demo.py
```

### 6. Hybrid QKD + ML-KEM Demo
Illustration only. The working protocol is `research/adaptive/protocol.py`:
```bash
python simulations/hybrid_crypto_demo.py
```

## Full-Stack Live Web Demo

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Start the AI server:
   ```bash
   python app.py
   ```
3. Open `http://localhost:5001`
4. Use the **Live AI Demo** section to replay recorded CICIDS2017 flows through the random forest. The demo blocks nothing. If the model does not load, run `python research/build_demo.py --write`.

## IEEE Paper

The LaTeX paper is in `ieee_paper_latex/`. To compile:
```bash
cd ieee_paper_latex
tectonic -X compile main.tex      # or pdflatex, bibtex, pdflatex, pdflatex
```

`main.tex` is the full paper (12 pages) and `short.tex` a 5-page version. Every number, table and figure in both is generated from `results/`. `make verify` fails if they differ. The draft has not been submitted or peer reviewed.

The notebook `cicids2017-safeml.ipynb` is third-party work by William Bridges, edited by Koorosh Aslansefat (SafeML), and is not part of this project's contribution.

## Author

**Rohan Sanjeev Moholkar**  
Department of IT, Manipal University Jaipur  
PBL-3: Quantum-Secured ABDM-Compatible Digital Health Identity System for India

## License

This project is part of academic coursework for PBL-3 at Manipal University Jaipur.