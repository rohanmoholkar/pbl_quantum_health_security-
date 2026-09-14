# Quantum-Secured ABDM-Compatible Digital Health Identity System (PBL-3)

A hybrid quantum-secured, consent-aware digital health identity architecture for India, integrating QKD, NIST PQC (ML-KEM, ML-DSA, SLH-DSA), ABDM/ABHA-compatible blockchain, and AI intrusion detection with explainability.

## Architecture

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
| 1. QKD | BB84 / GLLP / SMF-28 | Information-theoretic key exchange (with stated parameters) |
| 2. PQC | ML-KEM (FIPS 203), ML-DSA (FIPS 204), SLH-DSA (FIPS 205) | Post-quantum encryption & signatures |
| 3. Blockchain | Solidity 0.8.19 + ABHA Identity | RBAC+ABAC, consent management, break-glass, key rotation, audit |
| 4. AI IDS | Random Forest + MLP (CICIDS2017) | Intrusion detection with SHAP explainability |

## Installation

```bash
pip install -r requirements.txt
```

## Simulations

### 1. QKD Feasibility Model
Models photon loss over fiber and calculates Secure Key Rate with explicit parameters:
```bash
python simulations/qkd_model.py
```

### 2. PQC Benchmark (Expanded)
Compares 6 algorithms across 6 sub-metrics (KeyGen, Encap/Sign, Decap/Verify, PK size, CT/Sig size, security):
```bash
python simulations/pqc_compare.py
```

### 3. CICIDS2017 Training Pipeline (Expanded Metrics)
Full training with Precision, Recall, F1, Macro-F1, PR-AUC, FPR/FNR, SHAP feature importance:
```bash
python simulations/cicids2017_training.py
```

### 4. Adversarial Robustness Evaluation
Tests IDS robustness against feature perturbation attacks:
```bash
python simulations/adversarial_robustness.py
```

### 5. Blockchain EHR Demo (ABDM-Compatible)
Full identity lifecycle: ABHA registration → consent → EHR update → break-glass → key rotation → revocation:
```bash
python simulations/blockchain_ehr_demo.py
```

### 6. Hybrid QKD + ML-KEM Demo
Hybrid key establishment with QKD failure fallback:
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
4. Use the **Live AI Demo** section to stream authentic CICIDS2017 network samples through the trained Random Forest model in real-time.

## IEEE Paper

The LaTeX paper is in `ieee_paper_latex/`. To compile:
```bash
cd ieee_paper_latex
pdflatex main.tex && bibtex main && pdflatex main.tex && pdflatex main.tex
```

### Key Paper Features
- Updated to NIST FIPS 203/204/205 terminology (ML-KEM, ML-DSA, SLH-DSA)
- ABDM/ABHA integration with consent-aware identity architecture
- Expanded AI results: Macro-F1, PR-AUC, per-class recall, FPR/FNR
- SHAP explainability for alert triage
- Adversarial robustness evaluation
- Expanded STRIDE table (6 columns: attack, layer, control, detection, recovery)
- Threat model assumptions explicitly defined
- Hybrid QKD+PQC cryptographic architecture with fallback

## Author

**Rohan Sanjeev Moholkar**  
Department of IT, Manipal University Jaipur  
PBL-3: Quantum-Secured ABDM-Compatible Digital Health Identity System for India

## License

This project is part of academic coursework for PBL-3 at Manipal University Jaipur.