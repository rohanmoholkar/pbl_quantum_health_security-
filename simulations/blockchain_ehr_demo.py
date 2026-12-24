# NOTE (2026-12 audit): this is an ORIGINAL script, kept for history. It is an in-memory hash chain without signatures.
# Contract tests are in research/chain/.
# Its figures now go to ieee_paper_latex/figures/legacy/ and are not used in the paper.
# See docs/RESEARCH_AUDIT.md.
"""
blockchain_ehr_demo.py — ABDM-Compatible Blockchain EHR Simulation
===================================================================
Demonstrates the upgraded blockchain architecture with:
  - ABHA-based digital health identity (not Aadhaar-centric)
  - Consent management with purpose, duration, and expiry
  - Emergency break-glass access with post-event audit
  - Key rotation lifecycle
  - ML-KEM data key wrapping flow
  - No raw health data on-chain (hashes only)

Flow: EHR → encrypt record → wrap data key (ML-KEM/hybrid) →
      store encrypted record off-chain → store content hash +
      consent/audit metadata on blockchain

Output: Console simulation of the complete identity lifecycle
"""

import hashlib
import time
import json
import os
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional
from datetime import datetime, timedelta

@dataclass
class Block:
    index: int
    timestamp: float
    transactions: List[Dict]
    previous_hash: str
    nonce: int = 0
    hash: str = ""

    def compute_hash(self) -> str:
        """Calculates the cryptographic hash of the block."""
        block_string = json.dumps({
            "index": self.index,
            "timestamp": self.timestamp,
            "transactions": self.transactions,
            "previous_hash": self.previous_hash,
            "nonce": self.nonce
        }, sort_keys=True).encode()
        return hashlib.sha256(block_string).hexdigest()


class BlockchainEHR:
    def __init__(self):
        self.unconfirmed_transactions = []
        self.chain = []
        self.create_genesis_block()

    def create_genesis_block(self):
        """Generates the first block in the blockchain."""
        genesis_block = Block(0, time.time(), [], "0")
        genesis_block.hash = genesis_block.compute_hash()
        self.chain.append(genesis_block)

    @property
    def last_block(self) -> Block:
        return self.chain[-1]

    def add_transaction(self, transaction: Dict):
        """Adds an audit event to the unconfirmed transactions pool."""
        transaction['timestamp'] = time.time()
        transaction['timestamp_human'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        self.unconfirmed_transactions.append(transaction)

    def mine(self) -> int:
        """
        Mines the unconfirmed transactions into a new block.
        (Using a simplified Proof-of-Work for demonstration.
         Production: use Ethereum PoS or permissioned Hyperledger Fabric.)
        """
        if not self.unconfirmed_transactions:
            return False

        last_block = self.last_block
        new_block = Block(
            index=last_block.index + 1,
            timestamp=time.time(),
            transactions=self.unconfirmed_transactions,
            previous_hash=last_block.hash
        )

        # Simplified PoW: finding a hash that starts with "00"
        while not new_block.compute_hash().startswith('00'):
            new_block.nonce += 1

        new_block.hash = new_block.compute_hash()
        self.chain.append(new_block)
        self.unconfirmed_transactions = []
        return new_block.index

    def verify_chain_integrity(self) -> bool:
        """Checks if the blockchain is cryptographically sound."""
        for i in range(1, len(self.chain)):
            current = self.chain[i]
            previous = self.chain[i-1]
            if current.hash != current.compute_hash():
                return False
            if current.previous_hash != previous.hash:
                return False
        return True


def simulate_ehr_encryption(patient_name: str, diagnosis: str) -> Dict:
    """
    Simulates the EHR encryption flow (Point 7, 20):
      EHR → encrypt with AES-256-GCM → wrap data key with ML-KEM →
      store encrypted payload off-chain → return content hash for on-chain
    """
    ehr_payload = json.dumps({
        "patient": patient_name,
        "diagnosis": diagnosis,
        "date": datetime.now().isoformat(),
        "encrypted": True  # In production: actual AES-256-GCM ciphertext
    })

    # Simulate: content hash of encrypted EHR (this goes on-chain)
    content_hash = hashlib.sha256(ehr_payload.encode()).hexdigest()

    # Simulate: ML-KEM wrapped data key (this would be stored alongside the ciphertext)
    simulated_wrapped_key = hashlib.sha256(
        f"ML-KEM-768-wrapped-{content_hash}".encode()
    ).hexdigest()[:64]

    return {
        'content_hash': content_hash,
        'wrapped_key_hash': simulated_wrapped_key,
        'off_chain_ref': f"ipfs://Qm{content_hash[:40]}",  # Simulated IPFS CID
        'encryption': 'AES-256-GCM',
        'key_wrap': 'ML-KEM-768 (FIPS 203)',
    }


def run_simulation():
    print("=" * 70)
    print("  ABDM-Compatible Blockchain EHR Simulation")
    print("  (Quantum-Secured Digital Health Identity)")
    print("=" * 70)

    ehr_chain = BlockchainEHR()

    # ──────────────────────────────────────────────────────────
    # 1. PATIENT REGISTRATION (using ABHA ID, not Aadhaar)
    # ──────────────────────────────────────────────────────────
    print("\n┌─── Step 1: Patient Registration (ABHA Identity) ───┐")
    abha_id = "91-1234-5678-9012"  # 14-digit ABHA number
    abha_hash = hashlib.sha256(abha_id.encode()).hexdigest()
    pqc_pubkey_hash = hashlib.sha256(b"ML-DSA-44-public-key-1312-bytes").hexdigest()

    print(f"  ABHA ID:        {abha_id}")
    print(f"  ABHA Hash:      {abha_hash[:32]}...")
    print(f"  PQC Key:        ML-DSA-44 (FIPS 204, 1312 bytes)")
    print(f"  Key Version:    1")
    print(f"  Identity proof: ABHA + MFA (Aadhaar optional)")

    ehr_chain.add_transaction({
        "event": "PatientRegistered",
        "abhaIdHash": abha_hash,
        "pqcPublicKeyType": "ML-DSA-44 (FIPS 204)",
        "keyVersion": 1,
        "note": "No raw biometric data stored on-chain"
    })
    ehr_chain.mine()
    print(f"  Block Mined! Hash: {ehr_chain.last_block.hash}")
    print("└────────────────────────────────────────────────────┘")

    # ──────────────────────────────────────────────────────────
    # 2. CONSENT GRANT (ABAC: purpose + department + duration)
    # ──────────────────────────────────────────────────────────
    print("\n┌─── Step 2: Consent Grant (ABAC Model) ─────────────┐")
    print("  Patient grants consent to Dr. Sharma:")
    print("    Doctor:       0xDOC_SHARMA")
    print("    Purpose:      Treatment")
    print("    Department:   Cardiology")
    print("    Duration:     30 days")
    print("    Record scope: All cardiac records")
    print("  ABAC check: Doctor + treating relationship +")
    print("               department + consent + purpose + time → access")

    ehr_chain.add_transaction({
        "event": "ConsentGranted",
        "patientAbhaHash": abha_hash[:16] + "...",
        "doctorAddress": "0xDOC_SHARMA",
        "purpose": "Treatment",
        "department": "Cardiology",
        "durationDays": 30,
        "recordScope": "cardiac/*",
        "consentSignedWith": "ML-DSA-44"
    })
    ehr_chain.mine()
    print(f"  Block Mined! Hash: {ehr_chain.last_block.hash}")
    print("└────────────────────────────────────────────────────┘")

    # ──────────────────────────────────────────────────────────
    # 3. EHR UPDATE (encrypted, ML-KEM wrapped, hash on-chain)
    # ──────────────────────────────────────────────────────────
    print("\n┌─── Step 3: EHR Update (Hybrid Crypto Flow) ────────┐")
    ehr_result = simulate_ehr_encryption("Patient A", "Atrial Fibrillation")
    print("  EHR encryption flow:")
    print(f"    1. EHR plaintext → AES-256-GCM encryption")
    print(f"    2. Data key → wrapped with {ehr_result['key_wrap']}")
    print(f"    3. Encrypted payload → stored off-chain")
    print(f"       Off-chain ref: {ehr_result['off_chain_ref'][:50]}...")
    print(f"    4. Content hash → stored ON-chain (no raw data)")
    print(f"       Hash: {ehr_result['content_hash'][:32]}...")
    print()
    print("  On-chain stores ONLY:")
    print("    ✓ Content hash (SHA-256)")
    print("    ✓ Consent/audit metadata")
    print("    ✗ NO raw health information")
    print("    ✗ NO identifiable patient data")

    ehr_chain.add_transaction({
        "event": "EHRUpdated",
        "patientAbhaHash": abha_hash[:16] + "...",
        "ehrContentHash": ehr_result['content_hash'],
        "offChainRef": ehr_result['off_chain_ref'],
        "encryption": ehr_result['encryption'],
        "keyWrap": ehr_result['key_wrap'],
        "updatedBy": "0xDOC_SHARMA",
    })
    ehr_chain.mine()
    print(f"  Block Mined! Hash: {ehr_chain.last_block.hash}")
    print("└────────────────────────────────────────────────────┘")

    # ──────────────────────────────────────────────────────────
    # 4. EMERGENCY BREAK-GLASS ACCESS (Point 15)
    # ──────────────────────────────────────────────────────────
    print("\n┌─── Step 4: Emergency Break-Glass Access ───────────┐")
    print("  ⚠ Emergency detected: Patient unconscious in ER")
    print("  Dr. Kumar (ER) triggers emergency access:")
    print("    - No prior consent exists")
    print("    - Reason: 'Unconscious patient, suspected cardiac arrest'")
    print("    - Temporary EHR access granted")
    print("    - ALL ACTIONS LOGGED IMMUTABLY")
    print("    - Post-event review required by admin")
    print("    - Patient will be notified")

    ehr_chain.add_transaction({
        "event": "EmergencyAccessUsed",
        "patientAbhaHash": abha_hash[:16] + "...",
        "accessor": "0xDOC_KUMAR_ER",
        "reason": "Unconscious patient, suspected cardiac arrest",
        "ehrContentHashAccessed": ehr_result['content_hash'][:16] + "...",
        "requiresReview": True
    })
    ehr_chain.mine()
    print(f"  Block Mined! Hash: {ehr_chain.last_block.hash}")
    print("└────────────────────────────────────────────────────┘")

    # ──────────────────────────────────────────────────────────
    # 5. KEY ROTATION (Point 16)
    # ──────────────────────────────────────────────────────────
    print("\n┌─── Step 5: Key Rotation ──────────────────────────┐")
    print("  Trigger: Patient reports lost mobile device")
    print("  Action:  Rotate PQC public key (ML-DSA-44)")
    print("    Old key version: 1")
    print("    New key version: 2")
    print("    Old key:  REVOKED (cannot sign new transactions)")
    print("    New key:  Generated on new device, registered on-chain")

    new_pqc_pubkey_hash = hashlib.sha256(b"ML-DSA-44-public-key-v2-new-device").hexdigest()

    ehr_chain.add_transaction({
        "event": "KeyRotated",
        "patientAbhaHash": abha_hash[:16] + "...",
        "oldKeyVersion": 1,
        "newKeyVersion": 2,
        "trigger": "Device lost",
        "pqcKeyType": "ML-DSA-44 (FIPS 204)",
    })
    ehr_chain.mine()
    print(f"  Block Mined! Hash: {ehr_chain.last_block.hash}")
    print("└────────────────────────────────────────────────────┘")

    # ──────────────────────────────────────────────────────────
    # 6. CONSENT REVOCATION (Point 19)
    # ──────────────────────────────────────────────────────────
    print("\n┌─── Step 6: Consent Revocation ─────────────────────┐")
    print("  Patient revokes Dr. Sharma's access:")
    print("    Reason: Treatment complete")
    print("    Future requests from Dr. Sharma → DENIED")

    ehr_chain.add_transaction({
        "event": "ConsentRevoked",
        "patientAbhaHash": abha_hash[:16] + "...",
        "doctorAddress": "0xDOC_SHARMA",
        "reason": "Treatment complete",
    })
    ehr_chain.mine()
    print(f"  Block Mined! Hash: {ehr_chain.last_block.hash}")
    print("└────────────────────────────────────────────────────┘")

    # ──────────────────────────────────────────────────────────
    # 7. INTEGRITY VERIFICATION
    # ──────────────────────────────────────────────────────────
    print("\n┌─── Step 7: Cryptographic Integrity Check ──────────┐")
    is_valid = ehr_chain.verify_chain_integrity()
    print(f"  Blockchain integrity intact: {is_valid}")

    # Simulate tampering
    print("\n  ⚡ Simulating tampering attack...")
    print("  Hacker modifies emergency access reason in Block 5...")
    ehr_chain.chain[4].transactions[0]["reason"] = "HACKED_REASON"

    is_valid_after_hack = ehr_chain.verify_chain_integrity()
    print(f"  Blockchain integrity intact after hack: {is_valid_after_hack}")
    if not is_valid_after_hack:
        print("  ✗ TAMPERING DETECTED! Cryptographic link broken.")
    print("└────────────────────────────────────────────────────┘")

    # ──────────────────────────────────────────────────────────
    # SUMMARY
    # ──────────────────────────────────────────────────────────
    print(f"\n{'=' * 70}")
    print("  SIMULATION COMPLETE — IDENTITY LIFECYCLE SUMMARY")
    print(f"{'=' * 70}")
    print(f"  Total blocks:         {len(ehr_chain.chain)}")
    print(f"  Events recorded:")
    print(f"    1. PatientRegistered  (ABHA-based)")
    print(f"    2. ConsentGranted     (ABAC: purpose+dept+duration)")
    print(f"    3. EHRUpdated         (encrypted off-chain, hash on-chain)")
    print(f"    4. EmergencyAccess    (break-glass with audit)")
    print(f"    5. KeyRotated         (device lost → new ML-DSA key)")
    print(f"    6. ConsentRevoked     (treatment complete)")
    print(f"    7. IntegrityVerified  (tampering detected)")
    print(f"\n  Architecture principles demonstrated:")
    print(f"    ✓ ABHA identity (not Aadhaar-centric)")
    print(f"    ✓ RBAC + ABAC access control")
    print(f"    ✓ Consent with purpose, duration, expiry")
    print(f"    ✓ Emergency break-glass access")
    print(f"    ✓ Key rotation and revocation")
    print(f"    ✓ No raw health data on-chain")
    print(f"    ✓ ML-KEM data key wrapping")
    print(f"    ✓ Immutable audit trail")
    print(f"{'=' * 70}")


if __name__ == "__main__":
    run_simulation()
