<div align="center">

# Quantum-Secured Digital Health Identity

**Hybrid quantum and post-quantum key exchange for health records: what helps, and what does not**

![Status](https://img.shields.io/badge/status-research%20prototype-f2a600)
![Python](https://img.shields.io/badge/python-3.12-257de0)
![Solidity](https://img.shields.io/badge/solidity-0.8.28-6a4ce2)
![Post-quantum](https://img.shields.io/badge/NIST-ML--KEM%20%7C%20ML--DSA-00a888)
![References](https://img.shields.io/badge/references-71%20verified-0aac23)
[![License](https://img.shields.io/badge/license-MIT-59636e)](LICENSE)

[**Full paper**](ieee_paper_latex/main.pdf) · [**5-page paper**](ieee_paper_latex/short.pdf) · [**Audit**](docs/RESEARCH_AUDIT.md) · [**Quick start**](#quick-start) · [**Demo**](#web-demo)

</div>

Health records stay sensitive for decades, so traffic recorded today could be decrypted by a future quantum computer. This project studies how a record exchange modelled on India's Ayushman Bharat Digital Mission (ABDM) could combine post-quantum cryptography with scarce keys from quantum key distribution (QKD). It also tests how far intrusion-detection scores can be trusted.

> [!IMPORTANT]
> This is a research prototype. It is not connected to or certified by ABDM, and it uses no patient data and no QKD hardware. The papers have not been submitted or peer reviewed.

## Key findings

<table>
<tr>
<td width="50%" valign="top">
<picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/assets/key_reservation_dark.svg">
<img alt="Line chart. When demand is twice the supply, 98 percent of sensitive sessions get a QKD key if 90 percent of the store is reserved, and 48 percent if keys are served in order of arrival." src="docs/assets/key_reservation_light.svg">
</picture>
<br><b>Reserve scarce keys.</b> When demand is twice the supply of a 100 km link, reserving QKD keys raises coverage of sensitive sessions from 48% to 98%. A fixed 90% reserve protects them as well as an adaptive one. Up to 75 km keys are plentiful and the reserve makes little difference.
</td>
<td width="50%" valign="top">
<picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/assets/unseen_attacks_dark.svg">
<img alt="Dot chart of attack families. Detection is near 100 percent for most families seen in training but falls below 6 percent for six families when they are withheld." src="docs/assets/unseen_attacks_light.svg">
</picture>
<br><b>High scores hide blind spots.</b> The five supervised models score F1 above 0.99 on known attacks. Yet XGBoost finds under 6% of the flows in six of eleven attack families when a family is absent from training.
</td>
</tr>
</table>

| Question | Result | Kind |
|---|---|---|
| What does the hybrid cost? | 727 µs of processor time and 9,083 bytes per session, against 675 µs and 8,988 bytes for post-quantum only | Measured |
| What if the quantum link fails? | New sessions use ML-KEM and X25519 only, at 717 µs instead of 727 µs | Measured |
| How far does QKD reach? | 158 km for our parameters; 108 to 258 km depending on detector dark counts | Simulated |
| Does adversarial training help? | Only with a control: models trained on modified attacks alone flag 41–90% of harmlessly modified normal traffic | Measured |

## How it works

<picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/assets/architecture_dark.svg">
<img width="100%" alt="Architecture. The requesting hospital asks the consent manager, which sends a signed consent to the hospital holding the record. The two gateways agree on a key with ML-KEM-768 and X25519, plus a QKD key if the reservation policy grants one. The holding hospital writes salted commitments to the consent ledger. Intrusion detection only raises alerts. The QKD link is simulated." src="docs/assets/architecture_light.svg">
</picture>

Every session uses post-quantum and classical keys. The policy decides which sessions also receive a QKD key. The dashed part is simulated.

| Layer | Built with | Role |
|---|---|---|
| **Post-quantum** | ML-KEM-768, ML-DSA-65, X25519 | Protects every session |
| **Quantum keys** | Decoy-state BB84 with finite-key limits (simulated) | Extra key for emergency and long-lived records |
| **Consent ledger** | Solidity, [`HealthIdentityV2.sol`](blockchain/HealthIdentityV2.sol) | Purpose, scope, department, expiry, emergency access |
| **Detection** | Six models on corrected CICIDS2017 and CICIoMT2024 | Alerts for staff; blocks nothing |

## Quick start

You need Python 3.12, a C compiler, OpenSSL 3.5 or later, and [tectonic](https://tectonic-typesetting.github.io) for the papers.

```bash
git clone https://github.com/rohanmoholkar/pbl_quantum_health_security-.git
cd pbl_quantum_health_security-
make setup        # create both Python environments
make data         # download and verify the datasets (about 600 MB)
make verify       # check papers against results and repeat seeded experiments
```

| Command | What it does |
|---|---|
| `make research` | Runs every experiment, then rebuilds tables, figures and papers |
| `make paper` | Rebuilds numbers, figures and both PDFs from stored results |
| `make references` | Checks every reference against Crossref, DataCite or its web page |
| `make test` | Checks the web demo: files served, labels and predictions |
| `make demo` | Starts the web demo |

## Web demo

`make demo`, then open <http://localhost:5001>. It replays recorded network flows through a random forest and shows the prediction next to the true label.

<img alt="Web demo: a terminal shows replayed network flows with true label, prediction and confidence" src="docs/assets/demo.png" width="100%">

If the model does not load, run `.venv/bin/python research/build_demo.py --write`.

## Repository

```text
├── research/            experiments, paper generation and checks
├── results/             every stored result, with environment and logs
├── ieee_paper_latex/    main.tex (12 pages), short.tex (5 pages), figures
├── docs/                audit, literature review, methods, limitations, reviews
├── blockchain/          original and revised consent contracts
├── app.py, web/         web demo
├── tests/               smoke test for the web demo
├── datasets/, models/   CICIDS2017 and the demo model
├── simulations/         original scripts, kept for history
├── scripts/             original report generators, kept for history
└── notebooks/           third-party notebook
```

## Documentation

| Document | Content |
|---|---|
| [Research audit](docs/RESEARCH_AUDIT.md) | Every original claim checked, old and new values, ABDM review |
| [Literature review](docs/LITERATURE_REVIEW.md) | 71 sources, each marked with how much of it was read |
| [Methodology](docs/EXPERIMENTAL_METHODOLOGY.md) | How to repeat everything |
| [Validation](docs/RESULTS_VALIDATION.md) | What was repeated and how closely it agreed |
| [Limitations](docs/RESEARCH_LIMITATIONS.md) | What the results do not show |
| [Reviews](docs/FINAL_REVIEW.md) | Critical self-review in the style of three referees, not peer review |

## About

PBL-3 project, *Quantum-Secured ABDM-Compatible Digital Health Identity System for India*, by **Rohan Sanjeev Moholkar**, Department of Information Technology, Manipal University Jaipur. To cite it, use **Cite this repository** in the sidebar.

**Data and credits.** CICIDS2017 (Sharafaldin et al.), its [corrected version](https://intrusion-detection.distrinet-research.be/CNS2022/) (Liu et al.) and the [rebuilt CICIoMT2024](https://zenodo.org/records/24382005) (Noura and Salman). The notebook in `notebooks/third_party/` is by William Bridges and Koorosh Aslansefat ([SafeML](https://github.com/ISorokos/SafeML)).

**License.** The code is released under the [MIT License](LICENSE). It does not cover the papers in `ieee_paper_latex/`, whose rights stay with the author, or third-party material: the datasets keep their providers' terms, and the SafeML notebook has [its own MIT notice](notebooks/third_party/LICENSE).
