# Quantum-Secured ABDM-Compatible Digital Health Identity System: research pipeline
# Needs macOS or Linux, Python 3.12, a C compiler, OpenSSL >= 3.5 (measured with 4.1.1) and tectonic.
#   make setup      create both Python environments
#   make data       download, verify and convert the intrusion-detection data
#   make research   run every experiment, then tables, figures and paper
#   make verify     check paper against results, repeat seeded experiments, compile
#   make test       smoke test of the web demo
#   make demo       start the web demo on http://localhost:5001
PY    := .venv/bin/python
CHAIN := .venv-chain/bin/python
SEEDS := 11 22 33 44 55
LOG    = 2>&1 | tee results/logs/$(1).log
SHELL := /bin/bash
.SHELLFLAGS := -o pipefail -c

.PHONY: setup data research qkd pqc adaptive chain ids references paper verify test demo
setup:
	python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
	python3.12 -m venv .venv-chain && .venv-chain/bin/pip install -r research/chain/requirements-chain.txt
data:
	$(PY) research/ids/prepare_data.py original $(call LOG,data_original)
	$(PY) research/ids/prepare_data.py improved $(call LOG,data_improved)
	$(PY) research/ids/prepare_data.py iomt $(call LOG,data_iomt)

# order matters: the simulation needs the QKD supply, the comparison needs all timings
research: qkd pqc adaptive chain ids paper
qkd:
	$(PY) research/qkd/run_qkd.py $(call LOG,qkd)
# timings: run on an idle machine; protocol first because the PQC script checks itself against it
pqc:
	$(PY) research/adaptive/protocol.py $(call LOG,protocol)
	$(PY) research/pqc/run_bench.py $(call LOG,pqc)
	$(PY) research/adaptive/run_tls.py $(call LOG,tls)
adaptive:
	$(PY) research/adaptive/simulate.py $(call LOG,adaptive_sim)
	$(PY) research/architecture/compare.py $(call LOG,architecture)
chain:
	$(CHAIN) research/chain/run_chain.py $(call LOG,chain)
ids:
	for p in orig_random orig_dedup impr_random impr_time iomt_random iomt_time; do $(PY) research/ids/evaluate.py $$p > results/logs/ids_$$p.log 2>&1 || exit 1; done
	for s in $(SEEDS); do $(PY) research/ids/adversarial.py $$s > results/logs/adv_$$s.log 2>&1 && $(PY) research/ids/adversarial_control.py $$s || exit 1; done
	for p in impr_time iomt_time; do for s in $(SEEDS); do $(PY) research/ids/unseen.py $$p $$s > results/logs/unseen_$${p}_$$s.log 2>&1 || exit 1; done; done
	for k in adversarial control unseen_impr_time unseen_iomt_time; do $(PY) research/ids/merge_parts.py $$k || exit 1; done
	for p in impr_time iomt_time; do $(PY) research/ids/explain.py $$p > results/logs/shap_$$p.log 2>&1 || exit 1; done
	$(PY) research/ids/operational.py
references:
	$(PY) research/verify_references.py $(call LOG,references)
paper:
	$(PY) research/paper_numbers.py
	$(PY) research/figures.py
	$(PY) research/readme_figures.py
	cd ieee_paper_latex && tectonic -X compile main.tex && tectonic -X compile short.tex
verify:
	$(PY) research/verify.py
test:
	$(PY) tests/test_app.py
demo:
	$(PY) app.py
