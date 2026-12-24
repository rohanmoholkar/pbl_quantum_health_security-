# Limitations

## What the results do not show

| Area | Limitation | Consequence |
|---|---|---|
| Deployment | Nothing was run in a hospital or against ABDM, not even its sandbox | No statement about clinical use, conformity or real load |
| QKD | No hardware. The model assumes known devices and stable alignment | Real key rates will be lower. Attacks on devices, authentication-key use and trusted relays are not modelled |
| Demand | Session rates, class shares, outages and store size are assumptions | The policy result is conditional. Coverage without a reserve is close to 1/load by arithmetic alone |
| Scarcity | It appears only near the distance limit, on shared links or after outages | For most hospital links, no policy is needed |
| Protocol | No formal proof or symbolic check; no side-channel protection | Not for production. Security rests on published combiner results |
| Timing | One Apple M4, both ends in one process | Phones, servers and medical devices will differ |
| Network | Delays are calculated | Loss, congestion and middleboxes are ignored |
| Ledger | Gas on a local virtual machine under Cancun rules. Under the newer data-fee floor (EIP-7623), an ML-DSA-65 signature costs 132,360 gas, not 52,944. The ledger signs with ECDSA | No latency or throughput result; the ledger is not quantum-safe |
| Intrusion data | Laboratory traffic; none from a hospital | Scores do not transfer |
| Rare attacks | Heartbleed has 3 test flows, ARP spoofing 46 | Their scores are unreliable |
| Remaining duplicates | 7.3% of benign test records in CICIoMT2024 repeat | Slightly optimistic false-positive rate |
| Models | Standard settings, capped training rows, no sequence or graph models | Not a search for the best detector |
| Evasion | Changes were made to flow features, not packets | Real attacks may be harder or easier. The defence was tested only against the kind of change it was trained on |
| Cost | Price of QKD equipment and fibre not estimated | No cost-benefit conclusion |

## Sources that could not be obtained

- ABDM Health Data Management Policy and the guidelines for providers and users: the official site timed out.
- Official ABDM encryption specification: only community code was available.
- Full text of the position paper on QKD by four European agencies.
- Gazette text of the DPDP Rules 2025: a government overview was used.
- Abstracts or full texts of the sources marked M or S in `LITERATURE_REVIEW.md`.
- The official CICIoMT2024 download, which asks for personal details. An openly licensed rebuild was used.

## Next steps, most useful first

1. Collect approved, de-identified session statistics and benign traffic from a partner hospital.
2. Run the gateway against the ABDM sandbox.
3. Verify the protocol with a symbolic tool such as Tamarin or ProVerif.
4. Replay modified packets through a real flow exporter.
5. Connect the key store to a QKD system through ETSI GS QKD 014.
6. Measure ML-KEM and ML-DSA on medical-device processors.
7. Compare the reserve with an optimal policy, for example from a Markov decision process.
