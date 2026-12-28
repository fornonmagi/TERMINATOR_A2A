# TERMINATOR — TARS-003 Authorization Authority Implementation Plan

**Document ID:** TARS-003  
**Version:** 0.2  
**Status:** APPROVED IMPLEMENTATION PLAN  
**Approval Basis:** TARS-003 Version 0.1 plan and approved TARS-002 decisions 1–74, including TARS-002-CRYPTO-002 Version 0.2  
**Project:** Operation Digital Buddy / TERMINATOR  
**Implementation Workspace:** `D:\Terminator_A2A\authorization_authority`

---

## 1. Mission and Purpose

TARS-003 establishes the implementation sequence for TERMINATOR's independent local Authorization Authority.

The Authorization Authority will provide centralized identity verification, credential issuance, policy evaluation, delegation, revocation, protected inter-agent communication, audit integrity, recovery, administration, and monitoring.

Its purpose is to ensure that every protected engineering operation is performed by an authenticated principal with currently valid authority for the requested resource and operation.

The governing engineering principle remains:

**We fix code. Period.**

The Authorization Authority establishes the security foundation required for that work. It does not operate government benefit systems, make individual eligibility decisions, or authorize access to systems outside an explicitly approved engagement.

## 2. Governing Architecture

The implementation shall follow the approved TARS-002 architecture.

- One centralized local Authorization Authority for the current workstation.
- A provider-independent cryptographic interface.
- Centralized credential signing.
- Principal-neutral authorization for human and artificial principals.
- Individual cryptographic identities for AI agents.
- Explicit organizational authority and delegated permissions.
- Hybrid RBAC and ABAC policy evaluation.
- Central Policy Decision Point (PDP) with enforcement at protected resources.
- Windows named-pipe communication with restrictive access controls.
- Immediate revocation and fail-closed protected operations.
- Append-only, integrity-protected audit records and signed checkpoints.
- Independent monitoring and controlled recovery.
- A future federation framework based on explicit, bilateral trust.

Invitation, discovery, registration, and A2A communication do not independently grant authorization.

## 3. Cryptographic Deployment Profiles

This plan incorporates the approved **TARS-002 Cryptographic Deployment Profile Amendment, Version 0.2**, recorded in:

`documentation\decisions\TARS-002-CRYPTO-002.md`

### 3.1 Local Development

- RSA-2048 with RS256 is permitted for isolated local development.
- Development private keys must be non-exportable.
- Development credentials must not be accepted as production trust anchors.
- Windows CNG may be used through the approved provider interface.
- Development and production trust configurations must remain separate.

### 3.2 Production Target

- RSA-3072 with RS256 remains the production target.
- Private signing keys must use approved protected cryptographic custody.
- Credential-signing and audit-signing keys must remain separate.
- Approved provider categories may include TPM, HSM, cloud-managed HSM, or another formally evaluated protected cryptographic service.

A physical TPM in every application server is not an architectural requirement.

### 3.3 Provider Qualification

The actual intended deployment environment must be assessed before production deployment.

Qualification must establish supported algorithms and key sizes, signing and verification compatibility, private-key protection, access controls, rotation, revocation, auditability, availability, and recovery capabilities.

No hardware or cloud capability may be assumed without verification.

### 3.4 No Silent Downgrade

If the production provider cannot satisfy the approved RSA-3072 requirements, production credential issuance and audit signing shall not begin.

Any proposed alternative requires documented security review, formal change control, testing, independent review, and explicit approval.

## 4. Implementation Phases

The following twelve phases define the implementation sequence.

### Phase 0 — Preparation

**Objective:** Establish an isolated, reproducible implementation workspace and verify foundational dependencies and local cryptographic capabilities.

Preparation activities:

- Create the independent Authorization Authority workspace.
- Establish the package and test directory structure.
- Create and verify an independent Python virtual environment.
- Pin and install required dependencies.
- Verify RSA signing and verification.
- Verify RFC 8785 canonicalization behavior.
- Verify preliminary SHA-256 hash-chain behavior.
- Verify PyJWT RS256 signing, verification, and tamper rejection.
- Investigate Windows CNG and TPM provider capabilities.
- Record verified environment limitations.
- Preserve Stage 4 and its databases.

**Recorded status:** Preparation and preliminary diagnostic work completed.

**Important limitations:** These diagnostics do not constitute a production implementation or complete security acceptance.

No Authorization Authority service, database, permanent signing key, or production credential has been created.

### Phase 1 — Windows Security and Key Management

**Objective:** Establish protected cryptographic key operations and the Windows security foundation.

Implementation work:

- Define the provider-independent cryptographic interface.
- Implement provider identification and capability reporting.
- Implement key creation, signing, verification, public-key retrieval, rotation, and retirement interfaces.
- Enforce development and production profile separation.
- Enforce private-key non-exportability.
- Establish service identity and access restrictions.
- Verify provider and actual key size.
- Prevent silent cryptographic downgrade.
- Implement separate credential-signing and audit-signing key roles.

Production capability must be qualified using the actual intended provider. The current workstation's RSA-2048 provider limitation must not be generalized to other hardware or deployment environments.

### Phase 2 — Principal Identity

**Objective:** Establish authenticated human, AI-agent, and organizational identities.

Implementation work:

- Map human Windows identities using authenticated SIDs.
- Establish individual AI-agent identity records.
- Implement AI proof-of-possession challenge-response.
- Use unique, unpredictable, single-use challenges.
- Bind challenges to agent identity, operation, resource, and session.
- Establish organizational identity and enrollment records.
- Implement agent lifecycle states:
  - `pending_enrollment`
  - `approved`
  - `active`
  - `suspended`
  - `revoked`
  - `retired`
- Prevent self-approval and self-enrollment into active authority.

Human and AI principals shall be evaluated using the same authorization policy engine.

### Phase 3 — Credential Issuance and Verification

**Objective:** Implement standards-based signed authorization credentials.

Implementation work:

- Implement the RFC 9068 JWT access-token profile.
- Enforce RFC 8725 validation requirements.
- Enforce RS256 only under the approved profile.
- Implement issuer, audience, subject, client identity, issue time, not-before, expiration, and token identifier validation.
- Enforce the 15-minute maximum credential lifetime.
- Enforce the approved 30-second clock-skew allowance.
- Implement trusted key identification and public-key verification.
- Bind credentials to principal identity and proof-of-possession.
- Reject malformed, duplicate-name, unsupported, or invalid claims and headers.
- Implement current revocation verification.
- Fail closed when protected authorization cannot be verified.

Credential issuance shall remain centralized. No agent may create, expand, or sign its own authority.

### Phase 4 — Policy Engine

**Objective:** Implement deterministic, principal-neutral authorization decisions.

Implementation work:

- Implement hybrid RBAC and ABAC.
- Enforce least privilege and deny overrides.
- Implement resource-specific permissions and constraints.
- Keep `read`, `propose_change`, `modify_code`, `approve_change`, `deploy`, and `administer` distinct.
- Implement the approved policy evaluation precedence.
- Implement versioned policy administration.
- Implement policy simulation and staged activation.
- Prevent stale policy proposals from overwriting newer versions.
- Require authorized review and approval for policy activation.
- Preserve the permanent version-controlled security Scenario Library.

The default decision shall be DENY.

The PDP shall return PERMIT, DENY, or INDETERMINATE. INDETERMINATE shall deny the protected operation.

### Phase 5 — Delegation and Revocation

**Objective:** Implement bounded authority delegation and immediate revocation.

Implementation work:

- Implement explicit delegation records.
- Enforce permission, scope, and duration attenuation.
- Prevent unauthorized onward delegation.
- Validate delegation chains and parent relationships.
- Reject cycles and chains exceeding the approved maximum depth of five, including the root.
- Ensure parent revocation invalidates dependent delegations.
- Implement immediate individual and organizational revocation.
- Terminate affected sessions and invalidate outstanding challenges.
- Require current authorization checks for every protected operation.

### Phase 6 — Protected Communication

**Objective:** Establish authenticated local communication between agents and the Authorization Authority.

Implementation work:

- Implement Windows named pipes.
- Apply restrictive ACLs and disable remote access.
- Use strict, versioned UTF-8 JSON messages.
- Validate request and sender identity.
- Enforce message schemas, size limits, timeouts, and request identifiers.
- Reject malformed, duplicate, expired, and replayed requests.
- Implement per-principal and global concurrency limits.
- Enforce the approved initial maximum of five concurrent requests per principal.
- Provide no unauthenticated alternative communication path.

A2A communication itself shall never be treated as proof of authorization.

### Phase 7 — Audit Writer

**Objective:** Establish authoritative, append-only security and authorization records.

Implementation work:

- Implement the approved audit event schema.
- Use UTC timestamps and monotonic sequence numbers.
- Implement SHA-256 event hashing.
- Apply RFC 8785 canonical JSON serialization.
- Use the approved domain prefix and format version.
- Include the preceding event hash.
- Exclude the stored `event_hash` from its own hash input.
- Implement a single authoritative audit writer.
- Commit required audit records before reporting protected operations as successful.
- Implement atomic database transactions and crash recovery.
- Prevent audit-record updates and deletion through application controls.

No credentials, private keys, secrets, or unnecessary sensitive information shall be written into audit records.

### Phase 8 — Signed Checkpoints and Recovery

**Objective:** Establish independently verifiable audit checkpoints and controlled recovery.

Implementation work:

- Implement a separate audit-signing key.
- Implement signed checkpoints every five minutes and after critical events.
- Include sequence, hash, timestamp, and signing-key identity.
- Maintain operational, independent local, and encrypted independent backup checkpoint storage.
- Verify chain continuity and checkpoint signatures.
- Detect missing, duplicate, altered, and out-of-order events.
- Block protected operations when audit integrity cannot be established.
- Prevent automatic reconstruction or silent repair of compromised audit history.
- Implement approved backup and restoration procedures.
- Test recovery against the approved RPO of 15 minutes and RTO of four hours.

Production TPM-backed keys shall not be exported into ordinary backups.

### Phase 9 — Administration and Emergency Controls

**Objective:** Establish controlled administrative operations and emergency suspension.

Implementation work:

- Implement authorized administrative identity verification.
- Require confirmation for sensitive human administrative operations.
- Apply the same authorization policy to human and AI administrators.
- Implement agent and organization suspension.
- Implement central emergency lockdown.
- Implement two-independent-principal approval for organization suspension and central lockdown restoration.
- Prevent an initiator from being the sole approver of those actions.
- Preserve audit records and evidence throughout emergency operations.
- Implement documented recovery and re-enrollment procedures.

### Phase 10 — Independent Monitoring

**Objective:** Provide visibility into the health and security of the Authorization Authority without granting monitoring systems administrative control.

Implementation work:

- Establish separate read-only monitoring.
- Monitor signing-key availability and status.
- Monitor credential issuance and revocation.
- Monitor database and audit integrity.
- Monitor named-pipe availability and rejected requests.
- Monitor service crashes, restarts, and recovery.
- Detect missing or invalid audit checkpoints.
- Generate alerts without granting monitoring components authority to alter policy, keys, or credentials.

### Phase 11 — Full Security Acceptance

**Objective:** Demonstrate that the complete Authorization Authority satisfies the approved security architecture before integration.

Acceptance activities:

- Execute the complete unit and integration test suites.
- Test authorized and unauthorized principals.
- Test signature validation, expiration, revocation, and replay resistance.
- Test proof-of-possession and delegation attenuation.
- Test policy conflicts and default-deny behavior.
- Test privilege escalation attempts.
- Test concurrency and atomicity.
- Test service interruption and recovery.
- Test audit tampering and checkpoint verification.
- Test provider failure and no-downgrade behavior.
- Test key rotation and replacement.
- Execute the complete permanent security Scenario Library.
- Preserve reproducible test evidence.
- Obtain independent security review.

Critical and high risks must be resolved before the affected capability is accepted. No critical risk may be accepted as an ordinary residual risk.

## 5. Database and Storage Principles

The initial implementation shall use SQLite behind repository and storage abstractions.

SQLite is not itself a security boundary.

Implementation must enforce:

- Restricted filesystem and database access.
- Dedicated service identity.
- Foreign-key enforcement.
- WAL mode where appropriate.
- Explicit transaction boundaries.
- Atomic state changes.
- Concurrency controls.
- Consistent backup and recovery.
- Audit integrity and independent checkpoint preservation.

Agents shall not receive direct access to the Authorization Authority database or private signing keys.

## 6. Testing and Evidence Requirements

Each phase shall produce:

- Implementation records.
- Unit and integration tests as applicable.
- Security test evidence.
- Documented limitations.
- Outstanding risks.
- Review and approval records.

Tests must distinguish successful execution from meaningful security verification. Weak assertions shall not be treated as proof of security.

Completed diagnostic tests shall not be represented as completed implementation acceptance.

## 7. Stage 4 Integration Gate

Stage 4 shall remain unchanged during independent Authorization Authority development.

Integration may begin only after:

1. All required implementation phases are complete.
2. Full security acceptance has passed.
3. Independent security review has been completed.
4. Integration design has been reviewed.
5. The project owner has explicitly authorized integration.

No Stage 4 agent, database, registry, or runtime behavior shall be modified merely because the Authorization Authority has been designed or partially implemented.

## 8. Implementation Status Register

| Area | Status |
|---|---|
| TARS-002 decisions 1–74 | Approved design |
| Cryptographic amendment 0.2 | Approved design |
| Authorization Authority workspace | Created |
| Independent Python environment | Created and verified |
| Dependency installation | Completed and verified |
| Preliminary cryptographic diagnostics | Passed |
| Local TPM capability investigation | Completed |
| Authorization Authority service | Not implemented |
| Authorization Authority database | Not created |
| Permanent signing keys | Not created |
| Phases 1–11 | Not yet implemented |
| Full security acceptance | Pending |
| Stage 4 integration | Not authorized |

## 9. Governing Rules

- Approved architectural decisions are binding until formally amended.
- Implementation shall not silently alter approved requirements.
- All security-sensitive changes shall be documented and tested.
- No unauthorized access or production modification is permitted.
- No agent may grant itself authority.
- No protected operation may proceed on an indeterminate authorization result.
- No integration shall occur before the acceptance gate and explicit approval.

## 10. Governing Principle

**The people are the reason. The software is the machinery.**

TERMINATOR shall build a trustworthy engineering workforce that identifies software defects, corrects code to comply with applicable requirements, and verifies the corrections.

**We do not rewrite the law to accommodate the software. We correct the software to comply with the law.**

**TERMINATOR fixes code. People get their lives back.**

---

**End of TARS-003 Implementation Plan — Version 0.2**