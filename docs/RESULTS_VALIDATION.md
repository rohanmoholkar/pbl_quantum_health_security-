# Results validation

`make verify` runs seven checks at the same time (20 to 30 s) and returns an error if one fails.

| Check | Question | Last result |
|---|---|---|
| numbers | Does every number and table in the paper equal `results/`? | PASS: 791 numbers, 13 tables |
| figures | Do the figures exist, and are they identical to a fresh drawing? | PASS: 8 figures |
| references | Is every citation defined, and every entry confirmed in a registry? | PASS: 71 entries |
| names | Are algorithm names, parameter sets, sizes and NIST categories correct? | PASS: 27 sizes, 9 categories |
| reruns | Do seeded experiments give the same values again? | PASS: 9,374 values identical; 9 of 9 protocol tests |
| latex | Do both papers compile without undefined references? | PASS: full paper 12 pages, short version 5 pages |
| data | Do the dataset files have the recorded SHA-256? | PASS: 10 files |

The number check covers values written with `\val{...}` and the generated tables. Parameters typed in the text (for example “7 days in 20 s steps”) were compared with `research/config.json` by hand. The `reruns` check repeats one of five seeds for detection; timings are not repeated.

## Checks against outside sources

| Result | Ours | Published | Source |
|---|---|---|---|
| Maximum distance, GYS parameters, infinite decoys | 142.01 km | 142.05 km | Ma et al. 2005 |
| Same, vacuum and weak decoy | 140.62 km | 140.55 km | Ma et al. 2005 |
| 27 key, ciphertext and signature sizes | equal | equal | FIPS 203 Table 3, FIPS 204 Table 2, FIPS 205 Table 2 |
| Original random forest accuracy | 0.99894 | 0.9989 | Original paper |

## Repeatability

| Experiment | Full repeat | Agreement |
|---|---|---|
| QKD, policy simulation, detection, unseen families, evasion, SHAP | Yes | Identical, or within 10⁻¹¹ |
| Gas and contract tests | Yes | Identical |
| Protocol timings | Yes | Within about 3% |
| TLS timings | Yes | Within about 1% |
| Primitive timings | Yes, after a redesign | See below |

**A benchmark that failed validation.** The first timing benchmark gave narrow confidence intervals, yet two runs differed by a factor of about two (median difference 48%). In the first run the parts of a handshake added up to 318 µs, while the whole handshake took 174 µs. The operating system had placed the program on slow cores. Choosing the run with the lower system load would have picked the wrong one. The benchmark now requests fast cores, uses five separate processes and is checked against the handshake time (ratio 0.95). Both early runs are in `results/pqc/earlier_runs/` and are not used.

**Claims corrected during validation**

| First version | Problem | Now |
|---|---|---|
| Adapting the key reserve is useless | Tested with one store size only | It does not help sensitive sessions, but helps routine sessions when the store is large |
| Adversarial training solves evasion | No benign control | Attack-only training flags 41–90% of harmlessly changed benign flows |
| Key rates at 25, 75 and 125 km | Taken from the nearest grid point | Computed at the exact distance |
| Gas values | Random call data changed them slightly | Fixed bytes |

## Performance items requested, and how far they were covered

| Item | Status | Value |
|---|---|---|
| Patient authentication | Partly measured | ML-DSA-65 sign 334 µs and verify 64 µs. Login and multi-factor steps are not implemented |
| Key establishment | Measured | 174 µs classical, 675 PQC, 14 QKD only, 727 hybrid |
| Encryption and decryption | Measured | 22 µs to encrypt 200 kB |
| Record retrieval | Calculated | 18.7 ms at 100 Mbit/s and 838 ms at 2 Mbit/s for 200 kB over 50 km (hybrid) |
| Consent verification | Measured | 64 µs signature check; contract rules tested |
| Ledger transaction latency | **Not measured** | No network was run; only gas is reported |
| Network overhead | Measured in bytes | 310 classical, 9,083 hybrid |
| Storage | Measured | 3,309 bytes per consent signature, against 71 for ECDSA |
| Memory | Measured (peak heap) | ML-KEM-768 9 kB, ML-DSA-65 101 kB, ECDSA 6 kB |
| Throughput | Derived from CPU time | 1,380 hybrid sessions/s per core, against 5,740 classical |
| Failure recovery | Simulated | Link up 97.3% of the time; sensitive coverage while it is down 37.4% with the reserve, 6.5% without (load 2) |
| QKD fallback | Measured | 717 µs: no added delay |
