# Research audit

Audit of the original project (branch `main`, commit `75aaf64`) and of what replaced it on `research-upgrade`.
Evidence is in `results/`; every script named here can be run again (see `EXPERIMENTAL_METHODOLOGY.md`).

**The system is a research prototype. It is not deployed, not connected to ABDM, and uses no patient data.**

| Class | Meaning |
|---|---|
| VERIFIED | Reproduced here, or confirmed in a primary source |
| PARTIALLY VERIFIED | True only under conditions the original did not state |
| SIMULATED | Output of a model with assumed parameters |
| UNSUPPORTED | No evidence in the repository or the cited source |
| INCORRECT | Contradicted by the code, a rerun or a primary source |

## 1. What exists

| Part | Original | Now |
|---|---|---|
| QKD | Key-rate formula with a constant 3% error rate | Decoy-state and finite-key model checked against two published distances. No hardware |
| PQC | Typed-in timings, never measured | Measured with OpenSSL 4.1.1 |
| Hybrid protocol | Flow illustration without real ML-KEM, ML-DSA or AES | Working protocol with real cryptography and simulated QKD keys |
| Consent contract | Solidity contract, never tested | Original tested; revised contract `HealthIdentityV2.sol` tested on a local EVM |
| Intrusion detection | Random forest and MLP on CICIDS2017, random split | Six models, three datasets, time-ordered splits, five seeds |
| Web demo | Runs only with one scikit-learn version; wrong labels | Works; replays recorded flows; blocks nothing |
| ABDM connection, FHIR profiles, login, hospital network | Described only | Still design only |

## 2. Claims of the original project

### Quantum key distribution

| Claim | Class | Evidence |
|---|---|---|
| The key rate approaches zero beyond about 120 km | INCORRECT | The original script itself gives 116 kbit/s at 120 km and 29.6 kbit/s at 150 km. It has no cut-off |
| The error rate is 3% at every distance | INCORRECT | It rises with distance because background counts dominate: 1.5% at 10 km, 5.1% at 150 km |
| Key rate follows the GLLP formula | INCORRECT | The equation used the total gain where the single-photon gain belongs, and ignored multi-photon pulses. Without decoys and at µ = 0.5, no key is provably secure at any distance |
| QKD gives information-theoretic security for the system | PARTIALLY VERIFIED | True for the raw key with ideal devices. HKDF and AES are computational |
| BB84 is cited to the GLLP paper | INCORRECT | BB84 is by Bennett and Brassard, 1984 |

### Post-quantum cryptography

| Claim | Class | Evidence |
|---|---|---|
| Benchmarks from an Intel i7-8700K / NIST Round 3 | UNSUPPORTED | `pqc_compare.py` contains constants; no benchmark existed |
| ML-KEM key generation is 16,000 times faster than RSA | INCORRECT | About 1,410 times here (ML-KEM-512 against RSA-2048). RSA keys are generated rarely, so the ratio says little about sessions |
| Security levels in bits | INCORRECT | NIST defines categories. ML-DSA-44 is category 2 |
| Artefact sizes | VERIFIED | Compared with the text of FIPS 203, 204 and 205 |
| The hybrid demo performs ML-KEM, ML-DSA and AES-256-GCM | INCORRECT | It hashes random bytes. It also concatenated keys under SHA-256, not HKDF, and switched at a fixed 120 km |

### Intrusion detection

| Claim | Class | Evidence |
|---|---|---|
| Random forest accuracy 99.89% | VERIFIED | 0.99894 when repeated, on a random split |
| Precision 99.91%, recall 99.85%, F1 99.88% | INCORRECT | 99.72%, 99.74%, 99.73%. The published values are not consistent with one another |
| MLP precision 99.50%, F1 99.40% | INCORRECT | 98.20% and 98.57% |
| Test data are independent | INCORRECT | 7.4% of test rows, and 16.8% of attack rows, have an exact copy in training. The scaler was fitted before the split |
| F1 stays above 95% up to noise σ = 0.1 | INCORRECT | 0.161 at σ = 0.01 and 0.045 at σ = 0.1, from the project's own script |
| DDoS detection 100% | PARTIALLY VERIFIED | Only for attack types seen in training |
| SHAP figure explains alert #10452 (98.7%) | UNSUPPORTED | The alert is invented; no such output exists |
| Isolation forest detects “90%+” or “17 of 20” | UNSUPPORTED | No isolation forest in the code. Measured here: 5.3% of CICIDS2017 attacks, 79.9% on medical IoT |
| Detector is suited to hospitals | UNSUPPORTED | No hospital data. Recall on unseen families falls to 0% |

### Blockchain, consent and ABDM

| Claim | Class | Evidence |
|---|---|---|
| Consent enforces purpose, department and scope | INCORRECT | Stored but never checked (contract test) |
| A revoked clinician loses access | INCORRECT | Could still read the record hash |
| No health information on the chain | INCORRECT | Emergency reasons and department names were published as text |
| Consent is signed with PQC | INCORRECT | `blockchain_ehr_demo.py` signs nothing |
| Expired and revoked consent is refused | VERIFIED | Contract test |
| Hashing an ABHA number hides it | INCORRECT | At most 10¹⁴ numbers: about 100 days on one core, hours on a graphics processor |
| 550 million beneficiaries | INCORRECT (outdated) | 96.43 crore (964 million) ABHA numbers on 12 August 2026, per the Press Information Bureau |
| DPDP Act is No. 60 of 2023 | INCORRECT | No. 22 of 2023 |
| 55% rise in breaches; India in the “top three” | UNSUPPORTED | No source found |

### General

| Claim | Class | Evidence |
|---|---|---|
| STRIDE residual risks in percent (average 7.2%) | UNSUPPORTED | Invented numbers |
| “Formally analysed”, “empirically validated” | UNSUPPORTED | No formal analysis or validation existed |
| “Zero fraud”, “guaranteed”, “securing data for the next century” (`docs/full_report.txt`) | UNSUPPORTED | Promotional; not testable |
| Four references | INCORRECT | Three DOIs are not registered, one belongs to an unrelated paper. See `LITERATURE_REVIEW.md` |
| `notebooks/third_party/cicids2017-safeml.ipynb` as project work | INCORRECT | Third-party notebook by William Bridges, edited by Koorosh Aslansefat (SafeML) |

### Web demo

| Claim | Class | Evidence |
|---|---|---|
| “Ground truth” label | INCORRECT, fixed | Labels did not follow the shuffle; the class agreed with the truth in 77.1% of rows, now 100% |
| Displayed flow values | INCORRECT, fixed | Names were shifted by one column and the values were standardised |
| “Source blacklisted”, “EHR access revoked” | INCORRECT, fixed | No code blocks anything |
| Runs after `pip install -r requirements.txt` | INCORRECT, fixed | The stored model could not be loaded by current scikit-learn |

## 3. Old and new values

| Quantity | Published | Reproduced or corrected | Kind |
|---|---|---|---|
| QKD cut-off, stated parameters | “≈120 km” | 158 km with decoys, 49 km without | Simulated |
| Key rate at 100 km | Constant-error curve | 44.1 kbit/s asymptotic; 29.7 kbit/s finite (10⁷ block) | Simulated |
| RSA-2048 / ML-KEM-512 key generation | 16,000× | 1,410× | Measured |
| Random forest F1, original protocol | 0.9988 | 0.9973 | Measured |
| Random forest FPR / FNR | 0.0009 / 0.0015 | 0.0007 / 0.0026 | Measured |
| MLP F1 / PR-AUC | 0.9940 / 0.9995 | 0.9857 / 0.9987 | Measured |
| Random forest F1, corrected data, time-ordered | – | 0.9941 ± 0.0002 | Measured |
| F1 under noise σ = 0.1 | > 0.95 | 0.045 | Measured |
| Consent rules that hold | all | 3 of 7 originally, 12 of 12 in V2 | Tested |
| Registering a patient on the ledger | – | 2,046,900 gas originally, 92,976 in V2 | Measured |

## 4. Choice of the research contribution

Scores 1 (weak) to 5 (strong). Effort: 5 means little effort. These are judgements made after the literature search.

| Direction | Originality | Feasibility | Reproducibility | Value | Effort | Literature | Sum |
|---|---|---|---|---|---|---|---|
| **1. Adaptive hybrid QKD + ML-KEM** | 3 | 5 | 5 | 4 | 3 | 5 | **25** |
| 2. PQC overhead for record exchange | 2 | 5 | 4 | 4 | 4 | 5 | 24 |
| 6. Hospital network simulation | 2 | 4 | 5 | 3 | 3 | 5 | 22 |
| 4. Consent and audit ledger costs | 2 | 5 | 5 | 3 | 4 | 3 | 22 |
| 5. Healthcare STRIDE model | 1 | 5 | 3 | 3 | 4 | 4 | 20 |
| 3. Risk-aware access monitoring | 4 | 1 | 1 | 5 | 1 | 3 | 15 |

Direction 3 may be the most valuable, but it needs hospital access logs, which we do not have. Inventing them would break the rules of this work. Direction 1 was implemented, with 2, 4 and 6 as its inputs.

### Contribution statement

> We evaluate which health-record sessions should receive scarce QKD keys when every session is already protected by ML-KEM-768 and X25519. Supply comes from a finite-key decoy-state model checked against published results, and the costs of four architectures are measured with real cryptography.

**What is not new.** Combining QKD and PQC (Garms 2024; Dosan 2026 on real fibre in healthcare). Reserving QKD keys by service class (Cheng 2011) and adaptive allocation (DDKA-QKDN, APR-QKDN 2022; Lauterbach 2026).

**What we did not find in earlier work.** The value of such a policy when a missing key means a post-quantum session and not a rejected one, for consent-based health records. The search covered the databases listed in `EXPERIMENTAL_METHODOLOGY.md` and cannot prove absence.

**Findings.** At twice the supply of a 100 km link, reservation raises the coverage of sensitive sessions from 48.1% to 98.3%. Most of this follows from simple arithmetic (coverage ≈ 1/load without a reserve); the simulation adds the losses from outages and daily peaks. A fixed 90% reserve covers sensitive sessions as well as an adaptive one at every store size tested; adapting only gives routine sessions more keys when the store is large (up to 9.9 points). Up to 75 km and 20 sessions/s, any policy works.

**Second finding.** Adversarial training on attack flows alone makes evasion nearly vanish, but the models then flag 41–90% of benign flows that were changed in the same harmless way. A benign control should be reported with every such defence.

## 5. ABDM architecture review

| Topic | Assessment and change |
|---|---|
| ABHA identity | The ABHA number identifies a health account. It is **not** Aadhaar, which is one possible means of verification at enrolment. The design never handles Aadhaar numbers |
| Exchange | HIP (holds records) and HIU (requests them) exchange encrypted data after the consent manager issues an artefact. The original drew the ledger into the data path; it now sits beside it |
| Consent | Purpose, record types, period and expiry are checked at each access (V2) |
| FHIR | Records follow the ABDM FHIR R4 profiles in the design. Not implemented |
| Authentication | ML-DSA-65 signed sessions. User login (multi-factor) is a requirement, not implemented |
| Access control | Role, department, purpose, scope and time. The gateway must enforce the contract's decision; a contract cannot stop a copy already made |
| Data minimisation | Salted commitments instead of names, ABHA numbers or free text |
| Encryption in transit | Community code shows that ABDM payload encryption uses Curve25519 key agreement, which a quantum computer would break. Adding ML-KEM is the main architectural recommendation |
| Encryption at rest | AES-256-GCM, one data key per record, wrapped by a rotating key |
| Audit | Append-only events make later changes evident to ledger members. They do not give privacy. For one institution a signed log is enough |
| Emergency access | Four hours, logged, flagged for review, patient informed. DPDP Act s. 7(f) allows processing in a life-threatening emergency |
| Rotation and revocation | Clinician status is checked at each access; keys can be rotated (34,349 gas) |
| Public chain | Not suitable, even for hashes of identifiers |
| DPDP | Rules of November 2025 require safeguards such as encryption, access control and logs. Append-only logs conflict with erasure, which is a further reason to keep only salted commitments and to delete the salt. This is an engineering reading, not legal advice |

The official ABDM policy documents could not be downloaded (the site timed out), so conformity with them is **not** confirmed.
