// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/**
 * @title HealthIdentity
 * @dev Quantum-Secured Digital Health Identity Smart Contract
 *      for India's ABDM-compatible healthcare ecosystem.
 *
 * Architecture Principles (per review):
 *   - ABHA-based digital health identity (not Aadhaar-centric)
 *   - NO raw health information on-chain; only hashes, consent
 *     metadata, and audit events
 *   - RBAC + ABAC (Attribute-Based Access Control)
 *   - Consent management with purpose, duration, and expiry
 *   - Emergency break-glass access with post-event audit
 *   - Key rotation and revocation support
 *   - ML-DSA (FIPS 204) compatible public key fields
 *
 * On-chain data:
 *   - Patient ABHA ID hash (pseudonymous)
 *   - PQC public key reference (ML-DSA-44, 1312 bytes)
 *   - EHR content hash (SHA-256 of encrypted off-chain record)
 *   - Consent grants with purpose/duration/expiry
 *   - Audit events (all state changes logged as Solidity events)
 *
 * Off-chain data (NOT on-chain):
 *   - Encrypted EHR payloads (IPFS/off-chain storage)
 *   - Raw biometric data
 *   - Patient PII
 */
contract HealthIdentity {

    address public admin;

    // ── Enums ────────────────────────────────────────────────
    enum AccessPurpose {
        Treatment,
        Diagnosis,
        Emergency,
        Research,       // De-identified only
        InsuranceClaim,
        Referral
    }

    // ── Structs ──────────────────────────────────────────────

    struct Patient {
        string abhaIdHash;       // SHA-256 hash of ABHA ID (pseudonymous)
        string pqcPublicKey;     // ML-DSA-44 public key (FIPS 204, 1312 bytes)
        string ehrContentHash;   // SHA-256 hash of encrypted off-chain EHR
        bool isRegistered;
        uint256 keyVersion;      // Incremented on key rotation
        uint256 registeredAt;    // Block timestamp of registration
    }

    struct ConsentGrant {
        address doctor;
        AccessPurpose purpose;
        string department;       // e.g., "Cardiology", "Radiology"
        uint256 grantedAt;
        uint256 expiresAt;       // Unix timestamp; 0 = indefinite
        bool isRevoked;
        string recordScope;      // Specific record hash or "*" for all
    }

    struct EmergencyAccess {
        address accessor;
        string reason;
        uint256 accessedAt;
        bool reviewed;           // Set to true after post-event review
        string reviewNotes;
    }

    // ── State Variables ──────────────────────────────────────

    mapping(address => Patient) public patients;
    mapping(address => bool) public authorizedDoctors;
    mapping(address => string) public doctorDepartment;

    // Patient => array of consent grants
    mapping(address => ConsentGrant[]) public consents;

    // Patient => array of emergency access records
    mapping(address => EmergencyAccess[]) public emergencyAccessLog;

    // Patient -> Doctor -> active consent index (-1 = none)
    // Note: Solidity doesn't have int mapping, so we use uint + a flag
    mapping(address => mapping(address => uint256)) private activeConsentIndex;
    mapping(address => mapping(address => bool)) private hasActiveConsent;

    // ── Events (Immutable Audit Trail) ───────────────────────

    event PatientRegistered(
        address indexed patientAddress,
        string abhaIdHash,
        uint256 timestamp
    );
    event EHRUpdated(
        address indexed patientAddress,
        string newEhrContentHash,
        address indexed updatedBy,
        uint256 timestamp
    );
    event ConsentGranted(
        address indexed patientAddress,
        address indexed doctorAddress,
        AccessPurpose purpose,
        string department,
        uint256 expiresAt,
        uint256 timestamp
    );
    event ConsentRevoked(
        address indexed patientAddress,
        address indexed doctorAddress,
        uint256 timestamp
    );
    event DoctorAuthorized(
        address indexed doctorAddress,
        string department,
        uint256 timestamp
    );
    event DoctorRevoked(
        address indexed doctorAddress,
        uint256 timestamp
    );
    event KeyRotated(
        address indexed patientAddress,
        uint256 newKeyVersion,
        uint256 timestamp
    );
    event EmergencyAccessUsed(
        address indexed patientAddress,
        address indexed accessor,
        string reason,
        uint256 timestamp
    );
    event EmergencyAccessReviewed(
        address indexed patientAddress,
        uint256 accessIndex,
        string reviewNotes,
        uint256 timestamp
    );

    // ── Modifiers ────────────────────────────────────────────

    modifier onlyAdmin() {
        require(msg.sender == admin, "Not authorized: Admin only");
        _;
    }

    modifier onlyRegisteredPatient() {
        require(patients[msg.sender].isRegistered, "Not authorized: Patient not registered");
        _;
    }

    modifier onlyAuthorizedDoctor() {
        require(authorizedDoctors[msg.sender], "Not authorized: Doctor not registered");
        _;
    }

    // ── Constructor ──────────────────────────────────────────

    constructor() {
        admin = msg.sender;
    }

    // ══════════════════════════════════════════════════════════
    // ADMIN FUNCTIONS
    // ══════════════════════════════════════════════════════════

    /**
     * @dev Admin authorizes a medical professional with department
     */
    function authorizeDoctor(address _doctor, string memory _department) external onlyAdmin {
        authorizedDoctors[_doctor] = true;
        doctorDepartment[_doctor] = _department;
        emit DoctorAuthorized(_doctor, _department, block.timestamp);
    }

    /**
     * @dev Admin revokes a doctor's authorization
     *      (e.g., doctor leaves hospital — Point 14)
     */
    function revokeDoctor(address _doctor) external onlyAdmin {
        authorizedDoctors[_doctor] = false;
        emit DoctorRevoked(_doctor, block.timestamp);
    }

    /**
     * @dev Admin reviews an emergency access event (Point 15)
     */
    function reviewEmergencyAccess(
        address _patient,
        uint256 _accessIndex,
        string memory _notes
    ) external onlyAdmin {
        require(_accessIndex < emergencyAccessLog[_patient].length, "Invalid access index");
        EmergencyAccess storage ea = emergencyAccessLog[_patient][_accessIndex];
        require(!ea.reviewed, "Already reviewed");

        ea.reviewed = true;
        ea.reviewNotes = _notes;
        emit EmergencyAccessReviewed(_patient, _accessIndex, _notes, block.timestamp);
    }

    // ══════════════════════════════════════════════════════════
    // PATIENT FUNCTIONS
    // ══════════════════════════════════════════════════════════

    /**
     * @dev Register a new patient using ABHA identity
     *      Aadhaar is optional identity-proofing, NOT the core ID.
     */
    function registerPatient(
        string memory _abhaIdHash,
        string memory _pqcPublicKey
    ) external {
        require(!patients[msg.sender].isRegistered, "Patient already registered");

        patients[msg.sender] = Patient({
            abhaIdHash: _abhaIdHash,
            pqcPublicKey: _pqcPublicKey,
            ehrContentHash: "",
            isRegistered: true,
            keyVersion: 1,
            registeredAt: block.timestamp
        });

        emit PatientRegistered(msg.sender, _abhaIdHash, block.timestamp);
    }

    /**
     * @dev Patient grants consent to a doctor with ABAC attributes
     *      (Point 18: Doctor + treating relationship + department +
     *       patient consent + purpose + time window → specific record)
     */
    function grantConsent(
        address _doctor,
        AccessPurpose _purpose,
        string memory _department,
        uint256 _durationSeconds,
        string memory _recordScope
    ) external onlyRegisteredPatient {
        require(authorizedDoctors[_doctor], "Doctor is not authorized by the network");

        uint256 expiresAt = _durationSeconds > 0
            ? block.timestamp + _durationSeconds
            : 0; // 0 = no expiry

        ConsentGrant memory consent = ConsentGrant({
            doctor: _doctor,
            purpose: _purpose,
            department: _department,
            grantedAt: block.timestamp,
            expiresAt: expiresAt,
            isRevoked: false,
            recordScope: _recordScope
        });

        consents[msg.sender].push(consent);
        uint256 consentIdx = consents[msg.sender].length - 1;
        activeConsentIndex[msg.sender][_doctor] = consentIdx;
        hasActiveConsent[msg.sender][_doctor] = true;

        emit ConsentGranted(
            msg.sender, _doctor, _purpose, _department,
            expiresAt, block.timestamp
        );
    }

    /**
     * @dev Patient revokes consent from a specific doctor (Point 19)
     */
    function revokeConsent(address _doctor) external onlyRegisteredPatient {
        require(hasActiveConsent[msg.sender][_doctor], "No active consent for this doctor");

        uint256 idx = activeConsentIndex[msg.sender][_doctor];
        consents[msg.sender][idx].isRevoked = true;
        hasActiveConsent[msg.sender][_doctor] = false;

        emit ConsentRevoked(msg.sender, _doctor, block.timestamp);
    }

    /**
     * @dev Patient rotates their PQC public key (Point 16)
     *      Triggers: device lost, credential compromise, normal expiration
     */
    function rotateKey(string memory _newPqcPublicKey) external onlyRegisteredPatient {
        patients[msg.sender].pqcPublicKey = _newPqcPublicKey;
        patients[msg.sender].keyVersion += 1;

        emit KeyRotated(msg.sender, patients[msg.sender].keyVersion, block.timestamp);
    }

    // ══════════════════════════════════════════════════════════
    // DOCTOR FUNCTIONS
    // ══════════════════════════════════════════════════════════

    /**
     * @dev Check if a doctor has valid (non-expired, non-revoked) consent
     */
    function _hasValidConsent(address _patient, address _doctor) internal view returns (bool) {
        if (!hasActiveConsent[_patient][_doctor]) return false;

        uint256 idx = activeConsentIndex[_patient][_doctor];
        ConsentGrant storage consent = consents[_patient][idx];

        if (consent.isRevoked) return false;
        if (consent.expiresAt > 0 && block.timestamp > consent.expiresAt) return false;

        return true;
    }

    /**
     * @dev Doctor updates the patient's EHR content hash
     *      Requires valid, non-expired consent (ABAC check)
     */
    function updateEHR(
        address _patient,
        string memory _newEhrContentHash
    ) external onlyAuthorizedDoctor {
        require(_hasValidConsent(_patient, msg.sender),
            "Not authorized: No valid consent (expired, revoked, or not granted)");

        patients[_patient].ehrContentHash = _newEhrContentHash;
        emit EHRUpdated(_patient, _newEhrContentHash, msg.sender, block.timestamp);
    }

    /**
     * @dev Retrieve the patient's EHR content hash
     *      (Patient or doctor with valid consent)
     */
    function getEHRHash(address _patient) external view returns (string memory) {
        require(
            msg.sender == _patient || _hasValidConsent(_patient, msg.sender),
            "Not authorized: No valid consent to view this record"
        );
        return patients[_patient].ehrContentHash;
    }

    // ══════════════════════════════════════════════════════════
    // EMERGENCY BREAK-GLASS ACCESS (Point 15)
    // ══════════════════════════════════════════════════════════

    /**
     * @dev Emergency access to patient EHR when normal consent
     *      flow cannot be completed (e.g., unconscious patient).
     *
     *      Flow:
     *        1. Emergency detected
     *        2. Doctor triggers emergencyAccess()
     *        3. Temporary EHR access granted (logged)
     *        4. All actions logged immutably
     *        5. Admin performs post-event review
     *        6. Patient is notified
     *
     *      NOTE: This should be rate-limited and monitored by the
     *      AI IDS for anomalous emergency access patterns.
     */
    function emergencyAccess(
        address _patient,
        string memory _reason
    ) external onlyAuthorizedDoctor returns (string memory) {
        require(patients[_patient].isRegistered, "Patient not registered");

        // Log the emergency access
        emergencyAccessLog[_patient].push(EmergencyAccess({
            accessor: msg.sender,
            reason: _reason,
            accessedAt: block.timestamp,
            reviewed: false,
            reviewNotes: ""
        }));

        emit EmergencyAccessUsed(_patient, msg.sender, _reason, block.timestamp);

        // Return the EHR hash (temporary access)
        return patients[_patient].ehrContentHash;
    }

    // ══════════════════════════════════════════════════════════
    // VIEW FUNCTIONS
    // ══════════════════════════════════════════════════════════

    function getConsentCount(address _patient) external view returns (uint256) {
        return consents[_patient].length;
    }

    function getEmergencyAccessCount(address _patient) external view returns (uint256) {
        return emergencyAccessLog[_patient].length;
    }

    function getPatientKeyVersion(address _patient) external view returns (uint256) {
        return patients[_patient].keyVersion;
    }
}
