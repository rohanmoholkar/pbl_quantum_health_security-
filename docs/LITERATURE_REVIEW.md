# Literature review

71 sources. Titles, authors, years and identifiers come from `ieee_paper_latex/references.bib`. `research/verify_references.py` looked up every entry in Crossref or DataCite, or opened its address, and compared title, year and authors (`results/references.json`).

**Basis** tells how well each source is known: **F** full text or the relevant tables read; **A** abstract or project page read; **M** only bibliographic data available, so the entry states no more than the title supports; **S** secondary knowledge, original text not obtained. Limitations are our own assessment unless the source states them.

## What the literature leaves open

| Question | Already answered by | Left open, and addressed here |
|---|---|---|
| Can QKD and PQC be combined safely? | Giacon 2018, Bindel 2019, Muckle 2020, Garms 2024 | Nothing. We reuse the construction |
| Can QKD and PQC protect medical data on real fibre? | Dosan 2026 | Nothing. We have no hardware |
| Should scarce QKD keys be reserved by class? | Cheng 2011; later DDKA-QKDN, APR-QKDN, Lauterbach 2026 | What the policy is worth when PQC always protects the session and supply follows finite-key bounds; whether adapting the reserve helps |
| Do detectors reach F1 above 0.99? | Many papers | How the same models behave on time-ordered data, unseen families and a benign control for adversarial training, on medical IoT traffic |

## 1. Quantum threat and post-quantum standards

**Polynomial-Time Algorithms for Prime Factorization and Discrete Logarithms on a Quantum Computer** (1997)  
Shor, Peter W. SIAM Journal on Computing. [doi:10.1137/S0097539795293172](https://doi.org/10.1137/S0097539795293172)  
`shor1997` · Basis A · *Method:* Quantum algorithm design and analysis. *Findings:* Factoring and discrete logarithms take polynomial time on a quantum computer. *Limits:* Says nothing about when such a machine will exist. *Relation:* Why RSA and elliptic-curve key exchange in the baseline are not long-term safe.

**How to factor 2048 bit RSA integers in 8 hours using 20 million noisy qubits** (2021)  
Gidney, Craig; Eker\aa, Martin. Quantum. [doi:10.22331/q-2021-04-15-433](https://doi.org/10.22331/q-2021-04-15-433)  
`gidney2021` · Basis A · *Method:* Resource estimate with surface-code assumptions. *Findings:* RSA-2048 in 8 hours with 20 million noisy qubits. *Limits:* Estimate; depends on assumed error rates and cycle times. *Relation:* Historic threat estimate.

**How to factor 2048 bit RSA integers with less than a million noisy qubits** (2025)  
Gidney, Craig. arXiv:2505.15917. [doi:10.48550/arXiv.2505.15917](https://doi.org/10.48550/arXiv.2505.15917)  
`gidney2025` · Basis A · *Method:* Improved estimate, same hardware assumptions. *Findings:* RSA-2048 in under a week with less than one million noisy qubits. *Limits:* Estimate; no such machine exists. *Relation:* Shows that the estimate moved by a factor of 20; replaces an outdated sentence in our draft.

**Module-Lattice-Based Key-Encapsulation Mechanism Standard** (2024)  
National Institute of Standards & Technology. NIST, FIPS, 203. [doi:10.6028/NIST.FIPS.203](https://doi.org/10.6028/NIST.FIPS.203)  
`fips203` · Basis F · *Method:* Standard. *Findings:* Defines ML-KEM-512/768/1024 and their sizes (Table 3). *Limits:* Security rests on Module-LWE, which is believed, not proven, hard. *Relation:* ML-KEM-768 is always used; measured sizes were checked against the table.

**Module-Lattice-Based Digital Signature Standard** (2024)  
National Institute of Standards & Technology. NIST, FIPS, 204. [doi:10.6028/NIST.FIPS.204](https://doi.org/10.6028/NIST.FIPS.204)  
`fips204` · Basis F · *Method:* Standard. *Findings:* Defines ML-DSA-44/65/87 (Table 2); ML-DSA-44 is category 2. *Limits:* As above. *Relation:* ML-DSA-65 signs transcripts and consent. Corrects the original's category error.

**Stateless Hash-Based Digital Signature Standard** (2024)  
National Institute of Standards & Technology. NIST, FIPS, 205. [doi:10.6028/NIST.FIPS.205](https://doi.org/10.6028/NIST.FIPS.205)  
`fips205` · Basis F · *Method:* Standard. *Findings:* Defines SLH-DSA with hash-only assumptions (Table 2). *Limits:* Large signatures, slow signing. *Relation:* Considered for rarely used root keys only.

**Transition to Post-Quantum Cryptography Standards** (2026)  
Moody, Dustin; Perlner, Ray; Regenscheid, Andrew; Robinson, Angela; Cooper, David. NIST, Internal Report, 8547. [doi:10.6028/NIST.IR.8547](https://doi.org/10.6028/NIST.IR.8547)  
`ir8547` · Basis F · *Method:* NIST transition plan, final version 2026. *Findings:* Quantum-vulnerable public-key algorithms are to be disallowed after 2035. *Limits:* US federal scope; not binding in India. *Relation:* Migration timeline.

**Recommendations for Key-Encapsulation Mechanisms** (2025)  
Alagic, Gorjan; Barker, Elaine; Chen, Lily; Moody, Dustin; Robinson, Angela; Silberg, Hamilton; et al. NIST, Special Publication, 800-227. [doi:10.6028/NIST.SP.800-227](https://doi.org/10.6028/NIST.SP.800-227)  
`sp800227` · Basis A · *Method:* NIST recommendation. *Findings:* How to use KEMs securely, including combined use. *Limits:* General guidance. *Relation:* Checks our use of KEM outputs as key-derivation input.

**Recommendation for Key Management: Part 1 – General** (2020)  
Barker, Elaine. NIST, Special Publication, 800-57 Part 1 Rev. 5. [doi:10.6028/NIST.SP.800-57pt1r5](https://doi.org/10.6028/NIST.SP.800-57pt1r5)  
`sp80057` · Basis M · *Method:* NIST recommendation. *Findings:* Key lifetimes and rotation. *Limits:* General; not health-specific. *Relation:* Key-rotation rules in the architecture.

**Recommendation for Key-Derivation Methods in Key-Establishment Schemes** (2020)  
Barker, Elaine; Chen, Lily; Davis, Richard. NIST, Special Publication, 800-56C Rev. 2. [doi:10.6028/NIST.SP.800-56Cr2](https://doi.org/10.6028/NIST.SP.800-56Cr2)  
`sp80056c` · Basis M · *Method:* NIST recommendation. *Findings:* Extract-then-expand key derivation. *Limits:* General. *Relation:* Basis of the key combiner.

**HMAC-based Extract-and-Expand Key Derivation Function (HKDF)** (2010)  
Krawczyk, Hugo; Eronen, Pasi. RFC 5869, IETF. [doi:10.17487/RFC5869](https://doi.org/10.17487/RFC5869)  
`rfc5869` · Basis A · *Method:* Specification. *Findings:* HKDF: HMAC-based extract and expand. *Limits:* Informational RFC. *Relation:* Replaces the original's plain SHA-256 over concatenated keys.

## 2. Quantum key distribution

**Quantum cryptography: Public key distribution and coin tossing** (2014)  
Bennett, Charles H.; Brassard, Gilles. Theoretical Computer Science. [doi:10.1016/j.tcs.2014.05.025](https://doi.org/10.1016/j.tcs.2014.05.025)  
`bb84` · Basis A · *Method:* Protocol proposal. *Findings:* Eavesdropping on a quantum channel disturbs it detectably. *Limits:* Idealised devices. *Relation:* The protocol we model. The original paper credited it to GLLP.

**Security of quantum key distribution with imperfect devices** (2004)  
Gottesman, Daniel; Lo, Hoi-Kwong; Lütkenhaus, Norbert; Preskill, John. Quantum Information and Computation. [doi:10.26421/QIC4.5-1](https://doi.org/10.26421/QIC4.5-1)  
`gllp2004` · Basis A · *Method:* Security proof. *Findings:* Key-rate bound for BB84 with small device flaws and weak coherent pulses. *Limits:* Asymptotic; pessimistic without decoys. *Relation:* Source of the key-rate formula.

**Quantum Key Distribution with High Loss: Toward Global Secure Communication** (2003)  
Hwang, Won-Young. Physical Review Letters. [doi:10.1103/PhysRevLett.91.057901](https://doi.org/10.1103/PhysRevLett.91.057901)  
`hwang2003` · Basis A · *Method:* Protocol proposal. *Findings:* Decoy pulses reveal photon-number-splitting attacks. *Limits:* Analysis not optimised. *Relation:* Why decoys are needed.

**Decoy State Quantum Key Distribution** (2005)  
Lo, Hoi-Kwong; Ma, Xiongfeng; Chen, Kai. Physical Review Letters. [doi:10.1103/PhysRevLett.94.230504](https://doi.org/10.1103/PhysRevLett.94.230504)  
`lo2005` · Basis A · *Method:* Security analysis. *Findings:* Decoy states give rates close to single-photon sources with the same hardware. *Limits:* Asymptotic. *Relation:* Same.

**Practical decoy state for quantum key distribution** (2005)  
Ma, Xiongfeng; Qi, Bing; Zhao, Yi; Lo, Hoi-Kwong. Physical Review A. [doi:10.1103/PhysRevA.72.012326](https://doi.org/10.1103/PhysRevA.72.012326)  
`ma2005` · Basis F · *Method:* Analytic bounds and simulation. *Findings:* Vacuum plus one weak decoy is nearly optimal; 142.05 km and 140.55 km for the GYS parameters. *Limits:* Asymptotic main result. *Relation:* Our model; we reproduce both distances (142.01 and 140.62 km).

**Concise security bounds for practical decoy-state quantum key distribution** (2014)  
Lim, Charles Ci Wen; Curty, Marcos; Walenta, Nino; Xu, Feihu; Zbinden, Hugo. Physical Review A. [doi:10.1103/PhysRevA.89.022307](https://doi.org/10.1103/PhysRevA.89.022307)  
`lim2014` · Basis F · *Method:* Finite-key security proof. *Findings:* Short closed-form bounds valid against general attacks. *Limits:* Assumes ideal phase randomisation and intensity control. *Relation:* Source of our finite-key supply.

**Quantum key distribution over 122 km of standard telecom fiber** (2004)  
Gobby, C.; Yuan, Z. L.; Shields, A. J. Applied Physics Letters. [doi:10.1063/1.1738173](https://doi.org/10.1063/1.1738173)  
`gys2004` · Basis A · *Method:* Experiment over 122 km. *Findings:* Error rate of 8.9% at 122 km. *Limits:* Early system, no decoys. *Relation:* Validation parameters.

**Fundamental limits of repeaterless quantum communications** (2017)  
Pirandola, Stefano; Laurenza, Riccardo; Ottaviani, Carlo; Banchi, Leonardo. Nature Communications. [doi:10.1038/ncomms15043](https://doi.org/10.1038/ncomms15043)  
`plob2017` · Basis A · *Method:* Information theory. *Findings:* Exact rate-loss limit for links without repeaters. *Limits:* Fundamental bound, far above real systems. *Relation:* Upper curve in Fig. 2.

**600-km repeater-like quantum communications with dual-band stabilization** (2021)  
Pittaluga, Mirko; Minder, Mariella; Lucamarini, Marco; Sanzaro, Mirko; Woodward, Robert I.; Li, Ming-Jun; et al. Nature Photonics. [doi:10.1038/s41566-021-00811-0](https://doi.org/10.1038/s41566-021-00811-0)  
`pittaluga2021` · Basis A · *Method:* Laboratory experiment. *Findings:* Twin-field QKD at 555 km (finite) and 605 km (asymptotic). *Limits:* Laboratory fibre. *Relation:* Shows there is no universal QKD distance limit.

**An integrated space-to-ground quantum communication network over 4,600 kilometres** (2021)  
Chen, Yu-Ao; Zhang, Qiang; Chen, Teng-Yun; et al. Nature. [doi:10.1038/s41586-020-03093-8](https://doi.org/10.1038/s41586-020-03093-8)  
`chen2021` · Basis M · *Method:* Deployed network. *Findings:* Integrated space-to-ground network over 4,600 km (title). *Limits:* Relies on trusted relays; abstract not obtained. *Relation:* Long distance needs trusted nodes.

**Secure quantum key distribution with realistic devices** (2020)  
Xu, Feihu; Ma, Xiongfeng; Zhang, Qiang; Lo, Hoi-Kwong; Pan, Jian-Wei. Reviews of Modern Physics. [doi:10.1103/RevModPhys.92.025002](https://doi.org/10.1103/RevModPhys.92.025002)  
`xu2020` · Basis A · *Method:* Review. *Findings:* Security with realistic devices, attacks and countermeasures. *Limits:* Review. *Relation:* Implementation attacks are outside our model and listed as a limitation.

**Quantum Key Distribution: A Networking Perspective** (2020)  
Mehic, Miralem; Niemiec, Marcin; Rass, Stefan; Ma, Jiajun; Peev, Momtchil; Aguado, Alejandro; et al. ACM Computing Surveys. [doi:10.1145/3402192](https://doi.org/10.1145/3402192)  
`mehic2020` · Basis A · *Method:* Review. *Findings:* QKD from a networking viewpoint. *Limits:* Review. *Relation:* Key stores and key management.

**The Evolution of Quantum Key Distribution Networks: On the Road to the Qinternet** (2022)  
Cao, Yuan; Zhao, Yongli; Wang, Qin; Zhang, Jie; Ng, Soon Xin; Hanzo, Lajos. IEEE Communications Surveys & Tutorials. [doi:10.1109/COMST.2022.3144219](https://doi.org/10.1109/COMST.2022.3144219)  
`cao2022` · Basis A · *Method:* Review. *Findings:* Architecture and evolution of QKD networks. *Limits:* Review. *Relation:* Same.

**Quantum Key Distribution (QKD); Protocol and data format of REST-based key delivery API** (2019)  
ETSI ISG QKD. ETSI GS QKD 014 V1.1.1. <https://www.etsi.org/deliver/etsi_gs/QKD/001_099/014/01.01.01_60/gs_qkd014v010101p.pdf>  
`etsi014` · Basis S · *Method:* Interface specification. *Findings:* REST interface that delivers keys with identifiers. *Limits:* Text not re-read for this review. *Relation:* Our key store follows its identifier-based delivery.

**Position Paper on Quantum Key Distribution** (2024)  
ANSSI; BSI; NLNCSA; Swedish NCSA. <https://www.bsi.bund.de/SharedDocs/Downloads/EN/BSI/Crypto/Quantum_Positionspapier.pdf>  
`bsiqkd2024` · Basis S · *Method:* Position paper of four European agencies. *Findings:* QKD is suited to niche uses at present; PQC has priority. *Limits:* Full text could not be downloaded; known from the publisher's page. *Relation:* Strongest argument against our topic; stated in the paper.

## 3. Combining QKD and PQC

**KEM Combiners** (2018)  
Giacon, Federico; Heuer, Felix; Poettering, Bertram. Public-Key Cryptography (PKC). [doi:10.1007/978-3-319-76578-5_7](https://doi.org/10.1007/978-3-319-76578-5_7)  
`giacon2018` · Basis M · *Method:* Provable security. *Findings:* How to combine KEMs so that one secure component suffices (title and later citations). *Limits:* Abstract not obtained. *Relation:* Basis of the combiner argument.

**Hybrid Key Encapsulation Mechanisms and Authenticated Key Exchange** (2019)  
Bindel, Nina; Brendel, Jacqueline; Fischlin, Marc; Goncalves, Brian; Stebila, Douglas. Post-Quantum Cryptography (PQCrypto). [doi:10.1007/978-3-030-25510-7_12](https://doi.org/10.1007/978-3-030-25510-7_12)  
`bindel2019` · Basis M · *Method:* Provable security. *Findings:* Hybrid key encapsulation and authenticated key exchange. *Limits:* Abstract not obtained. *Relation:* Same.

**Many a Mickle Makes a Muckle: A Framework for Provably Quantum-Secure Hybrid Key Exchange** (2020)  
Dowling, Benjamin; Hansen, Torben Brandt; Paterson, Kenneth G. Post-Quantum Cryptography (PQCrypto). [doi:10.1007/978-3-030-44223-1_26](https://doi.org/10.1007/978-3-030-44223-1_26)  
`muckle2020` · Basis M · *Method:* Provable security. *Findings:* Hybrid authenticated key exchange, including quantum-derived keys. *Limits:* Abstract not obtained. *Relation:* Closest protocol family; we give no new proof.

**Experimental Integration of Quantum Key Distribution and Post-Quantum Cryptography in a Hybrid Quantum-Safe Cryptosystem** (2024)  
Garms, Lydia; Para\"\iso, Taofiq K.; Hanley, Neil; Khalid, Ayesha; Rafferty, Ciara; Grant, James; et al. Advanced Quantum Technologies. [doi:10.1002/qute.202300304](https://doi.org/10.1002/qute.202300304)  
`garms2024` · Basis A · *Method:* Protocol and FPGA implementation. *Findings:* Authenticated hybrid exchange running with QKD hardware. *Limits:* No health workload, no key allocation. *Relation:* Shows that the combination is not our novelty.

**A Hybrid Encryption Framework Combining Classical, Post-Quantum, and QKD Methods** (2025)  
Raj, Amal; Balachandran, Vivek. arXiv:2509.10551. [doi:10.48550/arXiv.2509.10551](https://doi.org/10.48550/arXiv.2509.10551)  
`raj2025` · Basis A · *Method:* Prototype. *Findings:* EdDSA/ECDH, ML-DSA/ML-KEM and QKD combined; timing and network metrics. *Limits:* Preprint. *Relation:* Same.

**Hybrid Schemes of NIST Post-Quantum Cryptography Standard Algorithms and Quantum Key Distribution for Key Exchange and Digital Signature** (2025)  
Chen, Abel C. H. arXiv:2510.02379. [doi:10.48550/arXiv.2510.02379](https://doi.org/10.48550/arXiv.2510.02379)  
`chenhybrid2025` · Basis A · *Method:* Protocol design. *Findings:* ML-KEM with BB84 or E91, and hybrid signatures. *Limits:* Preprint. *Relation:* Same.

**Mixing Preshared Keys in the Internet Key Exchange Protocol Version 2 (IKEv2) for Post-quantum Security** (2020)  
Fluhrer, Scott; Kampanakis, Panos; McGrew, David; Smyslov, Valery. RFC 8784, IETF. [doi:10.17487/RFC8784](https://doi.org/10.17487/RFC8784)  
`rfc8784` · Basis A · *Method:* Internet standard. *Findings:* Mixes pre-shared keys into IKEv2. *Limits:* A key must already be shared. *Relation:* Practical way to inject QKD keys.

**Multiple Key Exchanges in the Internet Key Exchange Protocol Version 2 (IKEv2)** (2023)  
Tjhai, CJ; Tomlinson, M.; Bartlett, G.; Fluhrer, S.; Van Geest, D.; Garcia-Morchon, O.; et al. RFC 9370, IETF. [doi:10.17487/RFC9370](https://doi.org/10.17487/RFC9370)  
`rfc9370` · Basis A · *Method:* Internet standard. *Findings:* Several key exchanges in one IKEv2 set-up. *Limits:* No QKD-specific text. *Relation:* Same.

**Post-Quantum Traditional (PQ/T) Hybrid Key Agreement Mechanisms for TLS 1.3** (2026)  
Kwiatkowski, K.; Kampanakis, P.; Westerbaan, B. E.; Stebila, D. RFC 10024, IETF. [doi:10.17487/RFC10024](https://doi.org/10.17487/RFC10024)  
`rfc10024` · Basis A · *Method:* Internet standard. *Findings:* X25519MLKEM768 and two other hybrids for TLS 1.3. *Limits:* No QKD. *Relation:* Used in our TLS measurement.

**Post-Quantum Authentication in TLS 1.3: A Performance Study** (2020)  
Sikeridis, Dimitrios; Kampanakis, Panos; Devetsikiotis, Michael. Network and Distributed System Security Symposium (NDSS). [doi:10.14722/ndss.2020.24203](https://doi.org/10.14722/ndss.2020.24203)  
`sikeridis2020` · Basis A · *Method:* Measurement under realistic networks. *Findings:* At least two PQ signature candidates are viable in TLS 1.3 with little overhead. *Limits:* Pre-standard algorithms. *Relation:* Comparison for our TLS result.

**Benchmarking Post-quantum Cryptography in TLS** (2020)  
Paquin, Christian; Stebila, Douglas; Tamvada, Goutam. Post-Quantum Cryptography (PQCrypto). [doi:10.1007/978-3-030-44223-1_5](https://doi.org/10.1007/978-3-030-44223-1_5)  
`paquin2020` · Basis M · *Method:* Measurement. *Findings:* PQC in TLS (title). *Limits:* Abstract not obtained. *Relation:* Same.

## 4. Allocating scarce QKD keys

This group decides what can be claimed as new.

**A QoS-supported scheme for quantum key distribution** (2011)  
Cheng, Xianzhu; Sun, Yongmei; Ji, Yuefeng. International Conference on Advanced Intelligence and Awareness Internet (AIAI). [doi:10.1049/cp.2011.1461](https://doi.org/10.1049/cp.2011.1461)  
`cheng2011` · Basis M · *Method:* Scheme. *Findings:* QoS classes for QKD keys, with keys reserved for the top class. *Limits:* Only the publisher's record was available. *Relation:* **Precedes our policy idea.** We do not claim class-based reservation as new.

**DDKA-QKDN: Dynamic On-Demand Key Allocation Scheme for Quantum Internet of Things Secured by QKD Network** (2022)  
Chen, Liquan; Chen, Qianye; Zhao, Mengnan; Chen, Jingqi; Liu, Suhui; Zhao, Yongli. Entropy. [doi:10.3390/e24020149](https://doi.org/10.3390/e24020149)  
`ddka2022` · Basis A · *Method:* Simulation. *Findings:* Demand-dependent allocation improves use of quantum keys for IoT. *Limits:* No post-quantum fallback in the abstract. *Relation:* Adaptive allocation is not new either.

**APR-QKDN: A Quantum Key Distribution Network Routing Scheme Based on Application Priority Ranking** (2022)  
Chen, Liquan; Zhang, Ziyan; Zhao, Mengnan; Yu, Kunliang; Liu, Suhui. Entropy. [doi:10.3390/e24111519](https://doi.org/10.3390/e24111519)  
`aprqkdn2022` · Basis A · *Method:* Simulation. *Findings:* Requests ranked by priority, demand and update rate. *Limits:* Routing focus. *Relation:* Same.

**Buffer-aware relay assistance for QoS in trusted-relay QKD networks under time-varying key supply** (2026)  
Lauterbach, Filip; Mehic, Miralem; Voznak, Miroslav. Optical Switching and Networking. [doi:10.1016/j.osn.2026.100878](https://doi.org/10.1016/j.osn.2026.100878)  
`lauterbach2026` · Basis M · *Method:* Simulation. *Findings:* Buffer-aware relay assistance under time-varying supply. *Limits:* Abstract not obtained. *Relation:* Closest recent scheme.

**Quantum Key Distribution Networks - Key Management: A Survey** (2025)  
Dervisevic, Emir; Tankovic, Amina; Fazel, Ehsan; Kompella, Ramana; Fazio, Peppino; Voznak, Miroslav; et al. ACM Computing Surveys. [doi:10.1145/3730575](https://doi.org/10.1145/3730575)  
`dervisevic2025` · Basis A · *Method:* Survey. *Findings:* Key management in trusted-relay networks. *Limits:* Review. *Relation:* Overview used to look for earlier work.

**Multi-Criteria Routing for Cryptographic Key Exchange in QKD Networks: Survey, Taxonomy, and a Conceptual Optimization Framework** (2025)  
Cvitic, Ivan; Perakovic, Dragan; Pinto, Armando Nolasco. arXiv:2511.15465. [doi:10.48550/arXiv.2511.15465](https://doi.org/10.48550/arXiv.2511.15465)  
`cvitic2025` · Basis A · *Method:* Survey of 26 routing strategies. *Findings:* Key-aware routing cuts rejected requests by 25–40%. *Limits:* Preprint. *Relation:* Metrics there are rejection rates; ours is coverage with guaranteed fallback.

## 5. Quantum-safe health records and blockchain

**Secure Medical Data Transmission Using Quantum Key Distribution and Post-Quantum Cryptography in Real-World Fiber Networks** (2026)  
Dosan, Vasile-Laurentiu; Spooren, Paul; Moeckel, Sebastian; Zannotti, Alessandro; Lagarrigue, Alek; et al. arXiv:2608.18869. [doi:10.48550/arXiv.2608.18869](https://doi.org/10.48550/arXiv.2608.18869)  
`dosan2026` · Basis A · *Method:* Field deployment. *Findings:* QKD plus PQC over 140 km of installed fibre between a rural health kiosk and a university hospital; 22 days. *Limits:* The two links ran in separate periods; preprint. *Relation:* **Closest system.** It has real hardware, which we lack; it does not study key allocation.

**Long-Term Secure Distributed Storage Using Quantum Key Distribution Network With Third-Party Verification** (2022)  
Fujiwara, Mikio; Nojima, Ryo; Tsurumaru, Toyohiro; Moriai, Shiho; Takeoka, Masahiro; Sasaki, Masahide. IEEE Transactions on Quantum Engineering. [doi:10.1109/TQE.2021.3135077](https://doi.org/10.1109/TQE.2021.3135077)  
`fujiwara2022` · Basis A · *Method:* Protocol on a QKD network. *Findings:* Information-theoretic integrity protection for secret-shared storage. *Limits:* Needs a QKD network and a trusted calculator. *Relation:* Storage alternative.

**Authenticated Key Release for Electronic Health Records During Migration to Post-Quantum Cryptography** (2026)  
Albalwy, Faisal. Electronics. [doi:10.3390/electronics15214984](https://doi.org/10.3390/electronics15214984)  
`albalwy2026` · Basis A · *Method:* Protocol, symbolic analysis, tests. *Findings:* Record-key release during PQC migration; about 2 ms service latency. *Limits:* States itself that network and blockchain costs are excluded. *Relation:* Closest work on record keys.

**MedRec: Using Blockchain for Medical Data Access and Permission Management** (2016)  
Azaria, Asaph; Ekblaw, Ariel; Vieira, Thiago; Lippman, Andrew. 2nd International Conference on Open and Big Data (OBD). [doi:10.1109/OBD.2016.11](https://doi.org/10.1109/OBD.2016.11)  
`medrec2016` · Basis A · *Method:* Prototype. *Findings:* Blockchain log and permissions with records left at the provider. *Limits:* Proof of work; no field test. *Relation:* Origin of the off-chain pattern we use.

**Blockchain: A Panacea for Electronic Health Records?** (2019)  
Kassab, Mohamad; DeFranco, Joanna; Malas, Tarek; Graciano Neto, Valdemar Vicente; Destefanis, Giuseppe. IEEE/ACM 1st International Workshop on Software Engineering for Healthcare (SEH). [doi:10.1109/SEH.2019.00011](https://doi.org/10.1109/SEH.2019.00011)  
`kassab2019` · Basis A · *Method:* Literature review. *Findings:* Benefits and challenges of blockchain for health records. *Limits:* Preliminary. *Relation:* Counterweight to optimistic claims.

**Towards Post-Quantum Blockchain: A Review on Blockchain Cryptography Resistant to Quantum Computing Attacks** (2020)  
Fernández-Caramés, Tiago M.; Fraga-Lamas, Paula. IEEE Access. [doi:10.1109/ACCESS.2020.2968985](https://doi.org/10.1109/ACCESS.2020.2968985)  
`fernandez2020` · Basis A · *Method:* Review. *Findings:* Quantum threats to blockchains and candidate algorithms. *Limits:* Pre-standard. *Relation:* Our ledger still uses ECDSA. The original cited this with a wrong title.

## 6. ABDM, ABHA and Indian law

**Ayushman Bharat Digital Mission** (2026)  
National Health Authority, Government of India. <https://abdm.gov.in/>  
`abdm` · Basis S · *Method:* Official site. *Findings:* Building blocks: ABHA, consent manager, registries. *Limits:* The site timed out, so the health data policy could not be read. *Relation:* Context only.

**Ayushman Bharat Digital Mission factsheet, 12 August 2026** (2026)  
Press Information Bureau, Government of India. <https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/aug/doc2026812952101.pdf>  
`pibabha2026` · Basis F · *Method:* Government factsheet, 12 August 2026. *Findings:* 96.43 crore ABHA numbers and more than 110 crore linked records. *Limits:* Self-reported. *Relation:* Replaces “550 million beneficiaries”.

**FHIR Implementation Guide for ABDM** (2026)  
National Resource Centre for EHR Standards (NRCeS), C-DAC. <https://nrces.in/ndhm/fhir/r4/index.html>  
`nrcesfhir` · Basis S · *Method:* Implementation guide. *Findings:* FHIR R4 profiles for ABDM. *Limits:* Profiles not implemented here. *Relation:* Record format in the design.

**fidelius-cli: encryption and decryption for ABDM health-information exchange** (2026)  
mgrmtech. open-source implementation. <https://github.com/mgrmtech/fidelius-cli>  
`fidelius` · Basis A · *Method:* Community source code. *Findings:* Reproduces ABDM's record encryption: Curve25519 key agreement, HMAC-based derivation, AES-GCM. *Limits:* Not an official specification. *Relation:* Evidence that today's exchange uses quantum-vulnerable key agreement.

**The Digital Personal Data Protection Act, 2023** (2023)  
Parliament of India. Act No. 22 of 2023. <https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf>  
`dpdp2023` · Basis F · *Method:* Act No. 22 of 2023. *Findings:* Consent duties; processing allowed in a medical emergency (s. 7(f)). *Limits:* No technical detail. *Relation:* Emergency access and consent. The original cited a wrong Act number.

**Digital Personal Data Protection Rules, 2025: overview** (2025)  
Press Information Bureau, Government of India. <https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf>  
`dpdprules2025` · Basis F · *Method:* Government overview. *Findings:* Security safeguards and phased start. *Limits:* Overview; the gazette text was not obtained. *Relation:* Security duties.

## 7. Intrusion-detection data

**Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization** (2018)  
Sharafaldin, Iman; Habibi Lashkari, Arash; Ghorbani, Ali A. 4th International Conference on Information Systems Security and Privacy (ICISSP). [doi:10.5220/0006639801080116](https://doi.org/10.5220/0006639801080116)  
`cicids2017` · Basis A · *Method:* Testbed capture. *Findings:* Labelled flows with seven attack groups. *Limits:* Simulated enterprise, not a hospital. *Relation:* Data used by the original project.

**Troubleshooting an Intrusion Detection Dataset: the CICIDS2017 Case Study** (2021)  
Engelen, Gints; Rimmer, Vera; Joosen, Wouter. IEEE Security and Privacy Workshops (SPW). [doi:10.1109/SPW53761.2021.00009](https://doi.org/10.1109/SPW53761.2021.00009)  
`engelen2021` · Basis A · *Method:* Re-analysis. *Findings:* Errors in traffic, flows and labels; over 20% of traces rebuilt or relabelled. *Limits:* One dataset. *Relation:* Why results on the original files are weak evidence.

**Error Prevalence in NIDS datasets: A Case Study on CIC-IDS-2017 and CSE-CIC-IDS-2018** (2022)  
Liu, Lisa; Engelen, Gints; Lynar, Timothy; Essam, Daryl; Joosen, Wouter. IEEE Conference on Communications and Network Security (CNS). [doi:10.1109/CNS56114.2022.9947235](https://doi.org/10.1109/CNS56114.2022.9947235)  
`liu2022` · Basis A · *Method:* Re-analysis of two datasets. *Findings:* Further errors; corrected data and labelling logic released. *Limits:* —. *Relation:* The corrected data we use.

**Errors in the CICIDS2017 Dataset and the Significant Differences in Detection Performances It Makes** (2023)  
Lanvin, Maxime; Gimenez, Pierre-Fran\c cois; Han, Yufei; Majorczyk, Frédéric; Mé, Ludovic; Totel, Éric. Risks and Security of Internet and Systems (CRiSIS). [doi:10.1007/978-3-031-31108-6_2](https://doi.org/10.1007/978-3-031-31108-6_2)  
`lanvin2023` · Basis A · *Method:* Re-analysis. *Findings:* Mislabelled scans, duplicated and misordered packets. *Limits:* One dataset. *Relation:* Supports de-duplication.

**CICIoMT2024: A benchmark dataset for multi-protocol security assessment in IoMT** (2024)  
Dadkhah, Sajjad; Neto, Euclides Carlos Pinto; Ferreira, Raphael; Molokwu, Reginald Chukwuka; Sadeghi, Somayeh; Ghorbani, Ali A. Internet of Things. [doi:10.1016/j.iot.2024.101351](https://doi.org/10.1016/j.iot.2024.101351)  
`dadkhah2024` · Basis A · *Method:* Testbed with 40 medical IoT devices. *Findings:* 18 attacks in five groups. *Limits:* 15 of 40 devices are simulated. *Relation:* Medical traffic.

**IoT-PRISM: CICIoT2023, CICIoMT2024 and CIC IIoT 2025 Rebuilt from Their Packet Captures, with Sender-Derived Labels, Leakage-Controlled Splits and Flow Features for Intrusion Detection** (2026)  
Noura, Hassan N.; Salman, Ola. arXiv:2612.10484. [doi:10.48550/arXiv.2612.10484](https://doi.org/10.48550/arXiv.2612.10484)  
`prismpaper` · Basis F · *Method:* Rebuild from packet captures. *Findings:* Published features have wrong labels and leakage; 209 features and fixed time splits. *Limits:* Labels audited partly by language models; preprint. *Relation:* The version of CICIoMT2024 we use.

**Corrected-label, leakage-controlled flow records rebuilt from the packet captures of CICIoT2023, CICIoMT2024 and CIC IIoT 2025 (release 1.3)** (2026)  
Noura, Hassan N.; Salman, Ola. Zenodo. [doi:10.5281/zenodo.24382005](https://doi.org/10.5281/zenodo.24382005)  
`iotprism` · Basis A · *Method:* Dataset record. *Findings:* Release 1.3 with checksums. *Limits:* —. *Relation:* Data source.

## 8. Machine learning for intrusion detection

**Outside the Closed World: On Using Machine Learning for Network Intrusion Detection** (2010)  
Sommer, Robin; Paxson, Vern. IEEE Symposium on Security and Privacy. [doi:10.1109/SP.2010.25](https://doi.org/10.1109/SP.2010.25)  
`sommer2010` · Basis A · *Method:* Position paper. *Findings:* Intrusion detection differs from tasks where learning succeeds. *Limits:* Older traffic. *Relation:* Explains why unseen attacks and false alarms are tested.

**Dos and Don'ts of Machine Learning in Computer Security** (2022)  
Arp, Daniel; Quiring, Erwin; Pendlebury, Feargus; Warnecke, Alexander; Pierazzi, Fabio; Wressnegger, Christian; et al. 31st USENIX Security Symposium. <https://www.usenix.org/conference/usenixsecurity22/presentation/arp>  
`arp2022` · Basis A · *Method:* Review of 30 papers, experiments. *Findings:* Common pitfalls such as sampling bias and data snooping are widespread. *Limits:* —. *Relation:* Checklist for our protocol; the original had several of them.

**A Review on Challenges and Future Research Directions for Machine Learning-Based Intrusion Detection System** (2023)  
Thakkar, Ankit; Lohiya, Ritika. Archives of Computational Methods in Engineering. [doi:10.1007/s11831-023-09943-8](https://doi.org/10.1007/s11831-023-09943-8)  
`thakkar2023` · Basis M · *Method:* Review. *Findings:* Challenges for learning-based detection (title). *Limits:* Abstract not obtained. *Relation:* Background. Verifies an original reference.

**Modeling Realistic Adversarial Attacks against Network Intrusion Detection Systems** (2022)  
Apruzzese, Giovanni; Andreolini, Mauro; Ferretti, Luca; Marchetti, Mirco; Colajanni, Michele. Digital Threats: Research and Practice. [doi:10.1145/3469659](https://doi.org/10.1145/3469659)  
`apruzzese2022` · Basis A · *Method:* Threat modelling. *Findings:* Many published attacks assume unrealistic attackers. *Limits:* No new defence. *Relation:* Limits what our attacker may change.

**Intriguing Properties of Adversarial ML Attacks in the Problem Space** (2020)  
Pierazzi, Fabio; Pendlebury, Feargus; Cortellazzi, Jacopo; Cavallaro, Lorenzo. IEEE Symposium on Security and Privacy. [doi:10.1109/SP40000.2020.00073](https://doi.org/10.1109/SP40000.2020.00073)  
`pierazzi2020` · Basis A · *Method:* Formalisation, Android attack. *Findings:* Evasion must respect constraints of real objects. *Limits:* Malware, not flows. *Relation:* Same.

**From local explanations to global understanding with explainable AI for trees** (2020)  
Lundberg, Scott M.; Erion, Gabriel; Chen, Hugh; DeGrave, Alex; Prutkin, Jordan M.; Nair, Bala; et al. Nature Machine Intelligence. [doi:10.1038/s42256-019-0138-9](https://doi.org/10.1038/s42256-019-0138-9)  
`lundberg2020` · Basis A · *Method:* Algorithm. *Findings:* Exact Shapley values for trees. *Limits:* Explains a model, not causes. *Relation:* SHAP analysis.

**XGBoost: A Scalable Tree Boosting System** (2016)  
Chen, Tianqi; Guestrin, Carlos. 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining. [doi:10.1145/2939672.2939785](https://doi.org/10.1145/2939672.2939785)  
`xgboost2016` · Basis A · *Method:* Algorithm. *Findings:* Scalable gradient boosting. *Limits:* —. *Relation:* Model.

**Random Forests** (2001)  
Breiman, Leo. Machine Learning. [doi:10.1023/A:1010933404324](https://doi.org/10.1023/A:1010933404324)  
`breiman2001` · Basis M · *Method:* Algorithm. *Findings:* Random forests. *Limits:* Abstract not obtained. *Relation:* Model.

**Isolation Forest** (2008)  
Liu, Fei Tony; Ting, Kai Ming; Zhou, Zhi-Hua. IEEE International Conference on Data Mining (ICDM). [doi:10.1109/ICDM.2008.17](https://doi.org/10.1109/ICDM.2008.17)  
`iforest2008` · Basis A · *Method:* Algorithm. *Findings:* Anomaly detection by isolation, no labels. *Limits:* Threshold choice needed. *Relation:* The only model trained without attacks.

## References of the original paper

Checked with the same script (`results/references_original.json`).

| Original key | Problem | Action |
|---|---|---|
| `qkd_health_survey_2023` | DOI is not registered; no such paper found | Removed |
| `blockchain_ehr_survey_2022` | DOI is not registered; no such paper found | Removed |
| `pqc_iot_health_2024` | DOI is not registered; no such paper found | Removed |
| `ai_ids_healthcare_2023` | DOI belongs to a review of Android malware | Removed |
| Fernández-Caramés | Wrong title | Corrected |
| DPDP Act | Cited as No. 60 of 2023; it is No. 22 | Corrected |
| BB84 | Credited to the GLLP paper | Original paper cited |
| Breach statistics (“55% increase”, “top three”) | No source supports them | Claims removed |
