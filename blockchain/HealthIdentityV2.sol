// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/**
 * @title HealthIdentityV2
 * @notice Research prototype of a consent and audit registry. NOT audited, NOT for production.
 *
 * Differences from HealthIdentity.sol (kept unchanged for comparison), each covered by
 * research/chain/run_chain.py:
 *  1. The ABHA number never appears as a bare hash. A 14-digit number can be enumerated, so callers
 *     submit a commitment keccak256(abha, 32-byte random salt); the salt stays off-chain.
 *  2. Purpose, department, record scope and expiry are ENFORCED on access, not only stored.
 *  3. Revoking a clinician blocks every consent that names them, immediately.
 *  4. No free text and no department names on-chain: only keccak256 codes. Emergency reasons are
 *     stored as a salted commitment, because a reason such as "cardiac arrest" is health data.
 *  5. Break-glass access is time-boxed and leaves a review flag.
 *  6. Fixed-size commitments (bytes32) replace strings; the ML-DSA key is stored as a hash.
 *
 * What this contract does NOT provide:
 *  - Confidentiality. All state is public. canAccess() is a decision that an off-chain gateway must
 *    enforce before releasing a decryption key; it cannot stop anyone from reading chain state.
 *  - Post-quantum transaction authentication. Transactions are authorised by the chain's own
 *    signature scheme (secp256k1 on Ethereum). ML-DSA consent signatures are verified off-chain;
 *    only their hash is anchored here.
 */
contract HealthIdentityV2 {
    struct Patient { bytes32 abhaCommitment; bytes32 pqcKeyHash; bytes32 ehrHash; uint32 keyVersion; bool registered; }
    struct Consent { uint64 expiresAt; uint8 purpose; bytes32 department; bytes32 scope; bytes32 signatureHash; }
    struct Emergency { address accessor; uint64 expiresAt; bool reviewed; bytes32 reasonCommitment; }

    uint8 public constant PURPOSES = 6;
    uint64 public constant MAX_CONSENT = 365 days;
    uint64 public constant EMERGENCY_WINDOW = 4 hours;

    address public immutable admin;
    mapping(address => Patient) public patients;
    mapping(address => bytes32) public departmentOf;                       // zero = not authorised
    mapping(address => mapping(address => mapping(bytes32 => Consent))) private consents;  // patient, clinician, scope
    mapping(address => Emergency[]) private emergencies;

    event PatientRegistered(address indexed patient, bytes32 abhaCommitment);
    event ClinicianSet(address indexed clinician, bytes32 department);
    event ConsentGranted(address indexed patient, address indexed clinician, bytes32 indexed scope, uint8 purpose, uint64 expiresAt, bytes32 signatureHash);
    event ConsentRevoked(address indexed patient, address indexed clinician, bytes32 indexed scope);
    event RecordAnchored(address indexed patient, address indexed clinician, bytes32 ehrHash);
    event KeyRotated(address indexed patient, uint32 version, bytes32 pqcKeyHash);
    event EmergencyUsed(address indexed patient, address indexed clinician, uint256 index, bytes32 reasonCommitment);
    event EmergencyReviewed(address indexed patient, uint256 index);

    error NotAdmin(); error NotPatient(); error NotClinician(); error AlreadyRegistered(); error BadInput(); error NoConsent();

    modifier onlyAdmin() { if (msg.sender != admin) revert NotAdmin(); _; }
    modifier onlyPatient() { if (!patients[msg.sender].registered) revert NotPatient(); _; }
    modifier onlyClinician() { if (departmentOf[msg.sender] == 0) revert NotClinician(); _; }

    constructor() { admin = msg.sender; }

    function setClinician(address c, bytes32 department) external onlyAdmin { departmentOf[c] = department; emit ClinicianSet(c, department); }

    function registerPatient(bytes32 abhaCommitment, bytes32 pqcKeyHash) external {
        if (patients[msg.sender].registered) revert AlreadyRegistered();
        if (abhaCommitment == 0 || pqcKeyHash == 0) revert BadInput();
        patients[msg.sender] = Patient(abhaCommitment, pqcKeyHash, 0, 1, true);
        emit PatientRegistered(msg.sender, abhaCommitment);
    }

    function rotateKey(bytes32 pqcKeyHash) external onlyPatient {
        if (pqcKeyHash == 0) revert BadInput();
        Patient storage p = patients[msg.sender];
        p.pqcKeyHash = pqcKeyHash; p.keyVersion += 1;
        emit KeyRotated(msg.sender, p.keyVersion, pqcKeyHash);
    }

    function grantConsent(address clinician, uint8 purpose, bytes32 department, bytes32 scope, uint64 duration, bytes32 signatureHash) external onlyPatient {
        if (departmentOf[clinician] == 0) revert NotClinician();
        if (purpose >= PURPOSES || duration == 0 || duration > MAX_CONSENT || scope == 0 || department == 0) revert BadInput();
        uint64 exp = uint64(block.timestamp) + duration;
        consents[msg.sender][clinician][scope] = Consent(exp, purpose, department, scope, signatureHash);
        emit ConsentGranted(msg.sender, clinician, scope, purpose, exp, signatureHash);
    }

    function revokeConsent(address clinician, bytes32 scope) external onlyPatient {
        if (consents[msg.sender][clinician][scope].expiresAt == 0) revert NoConsent();
        delete consents[msg.sender][clinician][scope];
        emit ConsentRevoked(msg.sender, clinician, scope);
    }

    /// @notice Attribute-based decision: clinician status, department, purpose, scope and time must all match.
    function canAccess(address patient, address clinician, uint8 purpose, bytes32 scope) public view returns (bool) {
        bytes32 dept = departmentOf[clinician];
        if (dept == 0) return false;
        Consent storage c = consents[patient][clinician][scope];
        return c.expiresAt >= block.timestamp && c.expiresAt != 0 && c.purpose == purpose && c.department == dept;
    }

    function anchorRecord(address patient, uint8 purpose, bytes32 scope, bytes32 ehrHash) external onlyClinician {
        if (!canAccess(patient, msg.sender, purpose, scope)) revert NoConsent();
        patients[patient].ehrHash = ehrHash;
        emit RecordAnchored(patient, msg.sender, ehrHash);
    }

    function emergencyAccess(address patient, bytes32 reasonCommitment) external onlyClinician {
        if (!patients[patient].registered) revert NotPatient();
        emergencies[patient].push(Emergency(msg.sender, uint64(block.timestamp) + EMERGENCY_WINDOW, false, reasonCommitment));
        emit EmergencyUsed(patient, msg.sender, emergencies[patient].length - 1, reasonCommitment);
    }

    function emergencyActive(address patient, address clinician, uint256 index) external view returns (bool) {
        if (index >= emergencies[patient].length) return false;
        Emergency storage e = emergencies[patient][index];
        return e.accessor == clinician && e.expiresAt >= block.timestamp && departmentOf[clinician] != 0;
    }

    function reviewEmergency(address patient, uint256 index) external onlyAdmin { emergencies[patient][index].reviewed = true; emit EmergencyReviewed(patient, index); }
}
