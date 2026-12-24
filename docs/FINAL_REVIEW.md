# Final review

Three critical reviews of the **current** paper and code, one per role in the brief. They were written by the same AI system that did the work, so they are self-assessments and do not replace outside reviewers. Points marked *fixed* were found in this review and corrected.

## Reviewer 1: cryptography and quantum communications

**Major concerns**

1. **No quantum hardware.** All QKD results come from an analytical model. Device attacks, drift, and the keys used to authenticate the classical channel are missing, so real supply will be lower.
2. **No proof for the protocol.** The key combiner follows published results, but the message flow, class label and fallback have not been checked with Tamarin or ProVerif. Nine self-tests are not a security argument.
3. **The main policy result is largely arithmetic.** Without a reserve, coverage is about 1/load. *Fixed:* the paper now says so and shows what the simulation adds.
4. **Practical need is weak.** Up to 75 km there is no shortage, and national agencies prefer PQC for most uses.

**Minor concerns**

- Finite-key security is per block. How failure probabilities add up over many blocks in the store is not discussed.
- Decoy intensities are optimised without hardware limits.
- ML-DSA-65 signs both sides, but registration and revocation of signing keys are only described.
- The ledger itself signs with ECDSA.

**Incorrect claims found**

- “Adapting the reserve gives nothing” held only for one store size. *Fixed* after a test with four sizes: it helps routine sessions when the store is large.
- “Millions of noisy qubits” was outdated. *Fixed* with the 2025 estimate.

**Missing experiments:** real QKD key-management interface; several hospitals sharing one link; comparison with an optimal policy; constrained devices.

**Recommended improvements:** symbolic verification first, then a test with an ETSI GS QKD 014 simulator.

**Overall assessment:** The model is now correct and checked against published values, and the claims fit the evidence. The cryptographic novelty is small. *Major revision* for a cryptography venue.

## Reviewer 2: machine learning and cybersecurity

**Major concerns**

1. **No hospital traffic.** Both datasets are laboratory recordings. Conclusions about hospitals are limited to warnings.
2. **Evasion is emulated on flow features.** No packet was changed and replayed, so some modified flows may be impossible, and some real attacks are missed.
3. **The defence is tested only against what it was trained on.** Its low evasion rate (at most 2.2%) must not be read as general robustness. The paper says so.
4. **Withheld families are few and unequal.** ARP spoofing has 46 test flows and web attacks 29, so their recall is very uncertain.

**Minor concerns**

- Models use standard settings. Tuning, sequence models and graph models were not tried.
- Training rows are capped, and the evasion experiments use smaller caps than the main comparison. *Fixed:* now stated.
- Intervals over five seeds do not cover differences between networks or days.
- 7.3% of benign test records in CICIoMT2024 repeat.
- Evasion rates in the text and in Table XIV differed without explanation (18.2% and 18.6%). *Fixed:* they use different test samples.

**Incorrect claims found**

- Original paper: “F1 above 95% up to σ = 0.1” (measured 0.045), several detector metrics, and an invented SHAP alert.
- Current paper: “says nothing about new attacks” was too strong. *Fixed.*

**Missing experiments:** training on one dataset and testing on another; change over weeks; packet replay; detection delay; analyst workload with real prevalence.

**Recommended improvements:** a cross-dataset test with shared features, and a trial on local benign traffic without blocking.

**Overall assessment:** The evaluation protocol is sound and much stronger than the original. The benign control for adversarial training is the most useful result. *Minor to major revision* for a security venue, depending on the demand for packet replay.

## Reviewer 3: IEEE paper review

**Major concerns**

1. **Two papers in one.** Key allocation and intrusion detection share a setting but no method. Each would be stronger alone.
2. **Modest originality.** The paper combines known parts. It says so, which is right, but a journal may ask for more.
3. **All policy inputs are assumed.** Without demand data from a hospital, the size of the gain cannot be transferred.
4. **The literature search was not systematic,** and some sources are known only by abstract or title.

**Minor concerns**

- Fourteen tables and nine figures in twelve pages are dense. Tables IV, V and VII could move to a supplement.
- Seven sources are preprints or data records from 2025 and 2026. Check for final versions before submission.
- “Data protection” is an engineering reading and needs a legal check.
- The page limit and format of the chosen venue have not been checked.

**Incorrect claims found**

- The title said “ABDM-Compatible”, which was never tested. *Fixed:* “ABDM-Oriented”.
- Original paper: four references that do not exist or do not match, a wrong Act number, and invented residual-risk percentages.

**Missing experiments:** ABDM sandbox; ledger latency on a permissioned network; cost of QKD equipment.

**Recommended improvements:** split the paper, or make one question central; obtain session statistics from one hospital; ask a domain expert to check the consent mapping.

**Overall assessment:** Honest, traceable and reproducible. It is suitable for a student or workshop venue after the author's own check. *Major revision* for a full journal. No statement about acceptance is made.

## Summary

| | Reviewer 1 | Reviewer 2 | Reviewer 3 |
|---|---|---|---|
| Soundness | Good, model only | Good | Good |
| Originality | Low | Moderate | Low to moderate |
| Reproducibility | High | High | High |
| Main obstacle | No hardware, no proof | No hospital data, no packet replay | Two topics, assumed demand |
