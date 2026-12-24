"""Compile both contracts, test claimed behaviour, and measure gas on a local EVM (py-evm via eth-tester).

Gas is deterministic for a given compiler and fork. No latency or throughput of a real network is measured.
Run with the separate environment in requirements-chain.txt.
"""
import hashlib, os, random, subprocess, sys
import solcx
from eth_tester import EthereumTester, PyEVMBackend
from web3 import EthereumTesterProvider, Web3
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import ROOT, save_json

SOLC = "0.8.28"
if SOLC not in map(str, solcx.get_installed_solc_versions()):
    solcx.install_solc(SOLC)
tester = EthereumTester(PyEVMBackend())
w3 = Web3(EthereumTesterProvider(tester))
admin, patient, doc, doc2, outsider = w3.eth.accounts[:5]
K = lambda s: Web3.keccak(text=s); rnd = random.Random(42).randbytes      # fixed bytes, so calldata gas is repeatable


def deploy(name):
    out = solcx.compile_files([f"{ROOT}/blockchain/{name}.sol"], output_values=["abi", "bin", "bin-runtime"], solc_version=SOLC,
                              optimize=True, optimize_runs=200, evm_version="cancun")
    c = next(v for k, v in out.items() if k.endswith(":" + name))
    r = w3.eth.wait_for_transaction_receipt(w3.eth.contract(abi=c["abi"], bytecode=c["bin"]).constructor().transact({"from": admin}))
    return w3.eth.contract(address=r.contractAddress, abi=c["abi"]), r.gasUsed, len(c["bin-runtime"]) // 2


def send(fn, frm): return w3.eth.wait_for_transaction_receipt(fn.transact({"from": frm, "gas": 25_000_000})).gasUsed
def ok(fn, frm):
    try: return True, fn.call({"from": frm})
    except Exception as e: return False, type(e).__name__
def advance(sec):
    tester.time_travel(w3.eth.get_block("latest")["timestamp"] + sec); tester.mine_block()


pk44 = rnd(1312).hex(); h = lambda b: hashlib.sha256(b).hexdigest()
v1, g1d, s1 = deploy("HealthIdentity"); gas1, gas2, tests = {"deploy": g1d}, {}, []
gas1["authorise clinician"] = send(v1.functions.authorizeDoctor(doc, "Cardiology"), admin); send(v1.functions.authorizeDoctor(doc2, "Emergency"), admin)
gas1["register patient"] = send(v1.functions.registerPatient(h(b"91-1234-5678-9012"), pk44), patient)
gas1["grant consent"] = send(v1.functions.grantConsent(doc, 0, "Cardiology", 3600, "cardiac/*"), patient)
gas1["anchor record hash"] = send(v1.functions.updateEHR(patient, h(b"x")), doc)
gas1["emergency access"] = send(v1.functions.emergencyAccess(patient, "Unconscious patient, suspected cardiac arrest"), doc2)
gas1["rotate key"] = send(v1.functions.rotateKey(rnd(1312).hex()), patient)


def t(contract, claim, expected, observed, note=""):
    tests.append(dict(contract=contract, claim=claim, expected=expected, observed=observed, holds=expected == observed, note=note))


# --- does V1 do what the paper said? -------------------------------------------------------------
send(v1.functions.grantConsent(doc, 3, "Radiology", 3600, "radiology/scan-7"), patient)   # purpose Research, other department, one record
t("V1", "Consent for another department and one record only: write to the whole-record hash is refused", False, ok(v1.functions.updateEHR(patient, h(b"y")), doc)[0],
  "department, purpose and recordScope are stored but never checked")
send(v1.functions.revokeDoctor(doc), admin)
t("V1", "After the admin revokes a doctor, their consents no longer give read access", False, ok(v1.functions.getEHRHash(patient), doc)[0], "getEHRHash() does not check authorizedDoctors")
t("V1", "Unauthorised party cannot read a patient's record hash from contract state", False, ok(v1.functions.patients(patient), outsider)[0], "`patients` is a public mapping; chain state is world-readable")
ev = v1.events.EmergencyAccessUsed().get_logs(from_block=0)
t("V1", "No health information appears on-chain", True, not any("cardiac" in e["args"]["reason"] for e in ev), "free-text emergency reason and department names are published in events")
advance(7200)
t("V1", "Expired consent is refused", False, ok(v1.functions.getEHRHash(patient), doc)[0])
send(v1.functions.authorizeDoctor(doc, "Cardiology"), admin); send(v1.functions.grantConsent(doc, 0, "Cardiology", 3600, "*"), patient); gas1["revoke consent"] = send(v1.functions.revokeConsent(doc), patient)
t("V1", "Revoked consent is refused", False, ok(v1.functions.getEHRHash(patient), doc)[0])
t("V1", "Stranger cannot anchor a record", False, ok(v1.functions.updateEHR(patient, h(b"z")), outsider)[0])

# --- V2 ------------------------------------------------------------------------------------------
v2, gas2["deploy"], s2 = deploy("HealthIdentityV2"); f = v2.functions; card, em, heart, scan = K("dept:cardiology"), K("dept:emergency"), K("scope:cardiac"), K("scope:scan-7")
gas2["authorise clinician"] = send(f.setClinician(doc, card), admin); send(f.setClinician(doc2, em), admin)
gas2["register patient"] = send(f.registerPatient(Web3.keccak(b"91123456789012" + rnd(32)), Web3.keccak(hexstr=pk44)), patient)
gas2["grant consent"] = send(f.grantConsent(doc, 0, card, heart, 3600, rnd(32)), patient)
gas2["anchor record hash"] = send(f.anchorRecord(patient, 0, heart, rnd(32)), doc)
gas2["emergency access"] = send(f.emergencyAccess(patient, rnd(32)), doc2)
gas2["rotate key"] = send(f.rotateKey(rnd(32)), patient)
acc = lambda who, purpose, scope: f.canAccess(patient, who, purpose, scope).call()
t("V2", "Matching consent is accepted", True, acc(doc, 0, heart))
t("V2", "Other purpose is refused", False, acc(doc, 3, heart)); t("V2", "Other record scope is refused", False, acc(doc, 0, scan))
send(f.setClinician(doc, em), admin); t("V2", "Clinician who moved department is refused", False, acc(doc, 0, heart)); send(f.setClinician(doc, b"\0" * 32), admin)
t("V2", "Revoked clinician is refused at once", False, acc(doc, 0, heart)); send(f.setClinician(doc, card), admin)
t("V2", "Emergency access is active inside its window", True, f.emergencyActive(patient, doc2, 0).call())
t("V2", "Another clinician cannot use that emergency grant", False, f.emergencyActive(patient, doc, 0).call())
gas2["revoke consent"] = send(f.revokeConsent(doc, heart), patient); t("V2", "Revoked consent is refused", False, acc(doc, 0, heart))
send(f.grantConsent(doc, 0, card, heart, 3600, rnd(32)), patient); advance(4 * 3600 + 60)
t("V2", "Expired consent is refused", False, acc(doc, 0, heart)); t("V2", "Emergency access lapses after 4 h", False, f.emergencyActive(patient, doc2, 0).call())
t("V2", "Stranger cannot anchor a record", False, ok(f.anchorRecord(patient, 0, heart, rnd(32)), outsider)[0])
t("V2", "Consent longer than 365 days is rejected", False, ok(f.grantConsent(doc, 0, card, heart, 366 * 86400, rnd(32)), patient)[0])

# --- unsalted ABHA hash: enumeration cost, measured on one core -----------------------------------
sp = subprocess.run(["openssl", "speed", "-seconds", "2", "-bytes", "16", "-evp", "sha256"], capture_output=True, text=True).stdout.split()
rate = float(sp[-1].rstrip("k")) * 1000 / 16
space = 10 ** 14
enum = dict(search_space=space, measured_hashes_per_s_one_core=rate, days_one_core=space / rate / 86400,
            assumed_gpu_hashes_per_s=2e10, hours_at_assumed_gpu_rate=space / 2e10 / 3600,
            note="One-core rate measured with openssl speed (16-byte messages); the GPU rate is an assumption (order of magnitude of one high-end GPU). Worst case: full space")
# cost model: EIP-1559 blocks
BLOCK_GAS_TARGET, SLOT = 30_000_000, 12
thr = {op: BLOCK_GAS_TARGET / g / SLOT for op, g in gas2.items() if op != "deploy"}
calldata = {n_: 16 * b for n_, b in (("ECDSA (64 B)", 64), ("ML-DSA-44 (2420 B)", 2420), ("ML-DSA-65 (3309 B)", 3309), ("SLH-DSA-128s (7856 B)", 7856))}
save_json("chain/summary.json", dict(kind="MEASURED gas on a local EVM; block capacity is arithmetic", solc=SOLC, evm="cancun rules, optimizer 200 runs",
          gas_v1=gas1, gas_v2=gas2, runtime_bytes=dict(v1=s1, v2=s2), tests=tests, abha_enumeration=enum,
          assumed_block_gas=BLOCK_GAS_TARGET, assumed_slot_s=SLOT, max_ops_per_s_if_chain_did_nothing_else=thr, signature_calldata_gas=calldata,
          signature_calldata_gas_eip7623_floor={k: v * 40 // 16 for k, v in calldata.items()}))
for k in gas1: print(f"{k:<22}{gas1[k]:>10,}{gas2[k]:>10,}  {gas2[k] / gas1[k]:.2f}x")
print("runtime bytes", s1, s2)
for x in tests: print("PASS" if x["holds"] else "FAIL", x["contract"], "|", x["claim"], "|", x["note"])
print(enum, thr)
if not all(x["holds"] for x in tests if x["contract"] == "V2"): sys.exit("V2 test failure")
