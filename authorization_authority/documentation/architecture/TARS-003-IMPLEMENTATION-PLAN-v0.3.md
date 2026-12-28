# TERMINATOR — TARS-003 Authorization Authority Implementation Plan

**Document ID:** TARS-003  
**Version:** 0.3  
**Status:** APPROVED IMPLEMENTATION PLAN — OWNER APPROVED  
**Approval Basis:** TARS-003 Version 0.2; approved TARS-002 decisions 1–74; TARS-002-CRYPTO-002 Version 0.2; TERM-ARCH-AUTH-001 Version 0.2; TARS-003-AMENDMENT-AUTH-001 Version 0.1; TARS-003-AMENDMENT-WORKSPACE-001 Version 0.1; and explicit owner approval of this consolidated plan  
**Project:** Operation Digital Buddy / TERMINATOR  
**Implementation Workspace:** `D:\Terminator_A2A\authorization_authority`  
**Supersedes:** TARS-003 Version 0.2 for implementation planning purposes. Version 0.2 remains preserved as the historical approved baseline.

---

## 1. Mission and Purpose

TARS-003 establishes the implementation sequence for TERMINATOR's independent local Authorization Authority.

The Authorization Authority will provide centralized identity verification, credential issuance, policy evaluation, authority grants, delegation, approval, revocation, protected inter-agent communication, audit integrity, recovery, administration, and monitoring.

Its purpose is to ensure that every protected engineering operation is performed by an authenticated principal with currently valid authority for the requested resource and operation.

The governing engineering principle is:

**We don't make the rules. We fix the code so that the machines follow the rules. Period.**

TERMINATOR's mission is to identify software defects, analyze applicable federal and state requirements, develop corrections, test those corrections, and verify that the software behaves as required.

TERMINATOR does not independently make law, rewrite eligibility policy, manipulate individual beneficiary cases, or authorize access to systems outside an explicitly approved engagement.

The Authorization Authority establishes the security foundation required for that mission. It governs which principals may perform which operations, on which resources, under what conditions, and with what evidence of authorization.

The people are the reason. The software is the machinery.

---

## 2. Governing Architecture

The implementation shall follow the approved TARS-002 architecture and subsequent approved amendments.

The architecture shall provide:

- One centralized local Authorization Authority for the current workstation.
- A provider-independent cryptographic interface.
- Centralized credential signing.
- Principal-neutral authorization for human, AI, and service principals.
- Individual cryptographic identities for AI agents.
- Explicit organizational identity and authority.
- Explicit authority grants and bounded delegated permissions.
- Hybrid role-based access control (RBAC) and attribute-based access control (ABAC).
- A central Policy Decision Point (PDP), with independent enforcement at protected resources.
- Separate approval and execution authority.
- Workspace-based authorization and permission inheritance.
- Dynamic, resource-aware agent orchestration.
- Windows named-pipe communication with restrictive access controls.
- Immediate revocation and fail-closed protected operations.
- Append-only, integrity-protected audit records and signed checkpoints.
- Independent monitoring and controlled recovery.
- A future federation framework based on explicit, bilateral trust.

Invitation, discovery, registration, directory presence, workspace discovery, file movement, task assignment, and A2A communication do not independently grant authorization.

No principal may create, approve, or expand its own authority.

The same authorization framework shall apply to human and AI principals. The framework shall evaluate the actual identity, authority, scope, constraints, and requested operation rather than treating a principal as authorized or unauthorized solely because it is human or artificial.

---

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

Qualification must establish:

- Supported algorithms and key sizes.
- Signing and verification compatibility.
- Private-key protection and non-exportability.
- Access controls and service identity restrictions.
- Key rotation and retirement.
- Revocation behavior.
- Auditability.
- Availability and failure behavior.
- Backup and recovery capabilities.

No hardware or cloud capability may be assumed without verification.

### 3.4 No Silent Downgrade

If the production provider cannot satisfy the approved RSA-3072 requirements, production credential issuance and audit signing shall not begin.

Any proposed alternative requires documented security review, formal change control, testing, independent review, and explicit approval.

---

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

No Authorization Authority service, database, permanent signing key, or production credential has been created merely by completing preparation.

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

### Phase 2 — Principal Identity and Enrollment

**Objective:** Establish authenticated human, AI-agent, service, and organizational identities.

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
- Establish principal records independently from authority grants.
- Ensure identity creation does not automatically grant operational permissions.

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

### Phase 4 — Policy Decision Engine and Workspace Authorization

**Objective:** Implement deterministic, principal-neutral authorization decisions and workspace-based permission inheritance.

#### 4.1 Policy Decision Engine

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

#### 4.2 Workspace Identity and Authorization

A workspace is an explicitly governed authorization boundary. It is not merely a directory, folder, project label, or current working directory.

Each workspace shall have:

- A unique workspace identity.
- A governing authority.
- A defined resource boundary.
- A versioned authorization profile.
- A baseline permission set.
- Membership and lifecycle records.
- An auditable relationship to its governing authority and any parent workspace.

#### 4.3 Workspace Membership and Baseline Inheritance

Once a principal has been authenticated and explicitly authorized as a member of a workspace, that principal automatically inherits the workspace's predefined baseline permissions.

Ordinary operations within those baseline permissions shall not require repetitive individual approval.

**Workspace baseline permissions are minimum guaranteed permissions, not maximum permission ceilings.**

The workspace baseline establishes what an authorized member receives automatically. It does not prevent additional valid authority from being granted through:

- Explicit delegation.
- Authorized role assignment.
- Task-specific grants.
- Additional authorized workspace membership.
- Other formally approved authority mechanisms.

Additional authority must remain within the governing authority's legitimate scope and must be independently validated.

A workspace profile cannot grant authority that its governing hierarchy does not possess.

#### 4.4 Workspace Restrictions and Inheritance

- A workspace baseline must not be silently reduced for an individual member.
- Higher-level mandatory restrictions and explicit denials remain enforceable.
- A restriction or exception affecting baseline permissions requires explicit authority, documentation, and audit.
- Workspace membership does not override a suspension, revocation, or mandatory security restriction.
- Revoking workspace membership removes permissions inherited through that membership.
- Separately granted authority must be evaluated independently when membership is revoked.

#### 4.5 Nested Workspaces

Nested workspaces are supported.

A child workspace:

- Inherits valid parent baseline permissions.
- May add permissions when its governing authority has the authority to grant them.
- May impose narrower resource boundaries and restrictions.
- Cannot silently remove inherited parent baseline permissions.
- Cannot exceed the authority available through its governing hierarchy.

Any authorized exception to inherited permissions must be explicit, documented, and auditable.

#### 4.6 Workspace Security Requirements

The implementation shall verify:

- Authorized membership results in automatic baseline inheritance.
- Ordinary operations within baseline permissions do not require repetitive approvals.
- Unauthorized principals cannot join or inherit workspace permissions.
- Directory presence or changing the current directory does not grant membership.
- Additional permissions require valid authority.
- Higher-level restrictions and explicit denials remain effective.
- Nested workspace inheritance behaves as specified.
- Membership revocation removes inherited permissions.
- Active sessions and subordinate activity are reevaluated after revocation.
- Workspace profiles, versions, membership changes, grants, restrictions, and authorization decisions are auditable.

### Phase 5 — Delegation, Approval, and Revocation

**Objective:** Implement bounded authority delegation, genuine delegated approval authority, separation of approval from execution, and immediate revocation.

#### 5.1 Delegation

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

A delegating principal cannot grant authority it does not possess or cannot legitimately delegate.

Delegated authority must be bounded by the delegator's own authority. Delegation shall not permit self-escalation or authority expansion through circular or indirect grants.

#### 5.2 Approval Authority

An AI principal may possess genuine delegated approval authority when that authority has been explicitly granted by a legitimate governing principal.

Human approval is not universally required merely because the authorized approving principal is an AI agent.

Approval authority must be:

- Explicitly granted.
- Bound to a defined operation or class of operations.
- Bound to scope and applicable constraints.
- Limited by duration and revocation conditions.
- Recorded in the authority and audit systems.
- Independently verifiable.

Approval decisions shall use the following defined outcomes:

- `APPROVED`
- `REJECTED`
- `DEFERRED`
- `ESCALATED`

An approval is valid only within its recorded scope and conditions.

#### 5.3 Approval and Execution Are Separate

Approval authority and execution authority are separate permissions.

An approval does not automatically grant the approving principal permission to execute the approved operation.

An executor must independently possess valid execution authority.

The enforcement mechanism must independently verify:

1. The identity of the approving principal.
2. The approving principal's authority at the time of approval.
3. The validity and scope of the approval.
4. The identity of the executing principal.
5. The executor's current authority for the operation and resource.
6. Any required separation-of-duties conditions.
7. Current revocation and policy state.

An agent's statement that an operation was approved is not sufficient evidence.

#### 5.4 Revocation

Revocation shall apply to affected credentials, authority grants, delegation descendants, sessions, challenges, and active protected operations as required by policy.

Every protected operation must be checked against current authorization state.

Revocation must fail closed if current authority cannot be established.

### Phase 6 — Protected Communication and Independent Execution Enforcement

**Objective:** Establish authenticated local communication and ensure protected resources independently enforce authorization.

#### 6.1 Protected Communication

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

#### 6.2 Independent Execution Enforcement

Protected resources must enforce authorization independently of the requesting agent.

The enforcement mechanism shall:

- Verify the authenticated principal.
- Verify current credentials and proof-of-possession where required.
- Obtain or validate the applicable policy decision.
- Verify any required approval independently.
- Verify the executor's separate execution authority.
- Enforce scope, resource, operation, and time constraints.
- Reject expired, revoked, replayed, or invalid authority.
- Deny operations when the decision is INDETERMINATE.
- Record the decision and required evidence in the audit system.

No agent may bypass enforcement by directly asserting that it has authority.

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
- Record identity, authority, delegation, approval, workspace, policy, enforcement, and revocation events.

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

Higher-impact operations require stronger evidence and authority.

Additional human approval is required when applicable law, governing policy, or an explicit separation-of-duties rule requires it—not merely because the acting principal is an AI agent.

Actions that could materially affect essential benefits, services, or individual rights require additional safeguards. TERMINATOR shall not independently suspend or terminate an individual's benefits or materially restrict access to essential services.

### Phase 10 — Independent Monitoring and Dynamic Agent Orchestration

**Objective:** Provide independent visibility into system health and support dynamic, resource-aware agent orchestration without granting monitoring systems or newly created agents unauthorized authority.

#### 10.1 Independent Monitoring

Implementation work:

- Establish separate read-only monitoring.
- Monitor signing-key availability and status.
- Monitor credential issuance and revocation.
- Monitor database and audit integrity.
- Monitor named-pipe availability and rejected requests.
- Monitor service crashes, restarts, and recovery.
- Detect missing or invalid audit checkpoints.
- Generate alerts without granting monitoring components authority to alter policy, keys, or credentials.

#### 10.2 Dynamic Agent Orchestration

The operational architecture shall support mission-driven dynamic agent creation and orchestration.

There shall be no fixed maximum number of agents in the operational architecture.

An initial testing configuration may use a maximum of ten agents. This is a testing configuration, not an operational architectural ceiling.

The orchestration system shall support:

- Creation of specialized agents when a mission requires them.
- Agent requests for subordinate specialist agents.
- Hierarchical coordination.
- Agent-to-agent communication.
- Shared work artifacts.
- Task assignment and reassignment.
- Workload distribution based on available resources.
- Monitoring of agent health and task progress.
- Controlled agent suspension and retirement.

#### 10.3 Resource-Aware Scheduling

Scheduling shall consider available:

- CPU capacity.
- RAM.
- GPU capacity and memory.
- Storage capacity and throughput.
- Network and communication capacity.
- Concurrency and workload limits.

Agent count and workload shall be bounded by actual available resources, configuration, scheduling, authorization, and security controls—not by a hardcoded operational maximum.

Resource availability does not grant authorization.

#### 10.4 Agent Identity and Authority Separation

Agent creation, identity enrollment, authority assignment, and activation are distinct operations.

- Creating an agent does not authorize it.
- Registering an agent does not authorize it.
- Assigning a task does not necessarily delegate authority.
- An agent may assign work without granting the recipient authority.
- An agent cannot self-create, self-approve, or self-expand its authority.
- Every agent must possess an independently verifiable identity and valid authority before performing protected operations.

Delegation depth remains limited to the approved maximum of five, including the root principal.

Dynamic orchestration must operate within the Authorization Authority's identity, policy, delegation, approval, enforcement, and audit controls.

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
- Test approval and execution separation.
- Test AI delegated approval authority.
- Test unauthorized approval and execution attempts.
- Test delegation-chain validation and revocation propagation.
- Test workspace membership and baseline permission inheritance.
- Test additional workspace grants and nested workspace behavior.
- Test membership revocation and active-session invalidation.
- Test dynamic agent creation and resource-aware scheduling.
- Test configurations exceeding ten agents where resources and test configuration permit.
- Test that task assignment does not independently grant authority.
- Execute the complete permanent security Scenario Library.
- Preserve reproducible test evidence.
- Obtain independent security review.

Critical and high risks must be resolved before the affected capability is accepted. No critical risk may be accepted as an ordinary residual risk.

---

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

All identity, authority, delegation, approval, workspace, policy, and audit state shall be accessed through authorized service interfaces.

---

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

Security tests shall include negative tests demonstrating that unauthorized operations are rejected, not merely positive tests demonstrating that authorized operations succeed.

Each completed work package must identify its implementation evidence, test evidence, unresolved risks, and review status.

Test results must be reproducible and traceable to the code, configuration, policy version, and test scenario used.

---

## 7. Stage 4 Integration Gate

Stage 4 shall remain unchanged during independent Authorization Authority development.

Integration may begin only after:

1. All required implementation phases are complete.
2. Full security acceptance has passed.
3. Independent security review has been completed.
4. Integration design has been reviewed.
5. The project owner has explicitly authorized integration.

No Stage 4 agent, database, registry, or runtime behavior shall be modified merely because the Authorization Authority has been designed or partially implemented.

Completion of this implementation plan does not itself authorize Stage 4 integration.

---

## 8. Implementation Work Package Register

The following work packages organize implementation across the approved phases. They do not replace or reduce the requirements of the phases.

| Work Package | Scope | Primary Phase |
|---|---|---|
| WP-01 | Principal identity and enrollment | Phase 2 |
| WP-02 | Authority grant models | Phases 2–4 |
| WP-03 | Delegation engine | Phase 5 |
| WP-04 | Approval service | Phases 4 and 9 |
| WP-05 | Policy decision engine | Phase 4 |
| WP-06 | Independent execution enforcement | Phases 4–6 |
| WP-07 | Dynamic agent orchestration | Phases 2, 6 and 10 |
| WP-08 | Audit and revocation integration | Phases 5, 7 and 8 |
| WP-09 | Security and integration testing | Phase 11 |

Work packages may depend on outputs from other work packages. Dependency order shall be documented before implementation begins.

No work package may bypass an approved phase requirement or the Stage 4 integration gate.

### 8.1 Work Package Completion Evidence

Each work package shall identify:

- Approved scope and requirements.
- Dependencies and prerequisites.
- Implementation components.
- Unit and integration tests.
- Security tests and negative test cases.
- Audit and evidence requirements.
- Outstanding defects and risks.
- Independent review requirements.
- Acceptance status.

A work package is not complete merely because code has been written. Completion requires evidence that its defined requirements have been implemented and verified.

---

## 9. Implementation Status Register

This register records the status at the time this plan is approved. It must be updated only when supported by implementation and verification evidence.

| Area | Status |
|---|---|
| TARS-002 decisions 1–74 | Approved design |
| Cryptographic amendment 0.2 | Approved design |
| TARS-003 Version 0.2 | Approved historical implementation plan |
| TARS-003 Version 0.3 | Approved consolidated implementation plan |
| TERM-ARCH-AUTH-001 Version 0.2 | Approved architecture |
| TARS-003-AMENDMENT-AUTH-001 Version 0.1 | Approved architectural amendment |
| TARS-003-AMENDMENT-WORKSPACE-001 Version 0.1 | Approved architectural amendment |
| Authorization Authority workspace | Created |
| Independent Python environment | Created and verified |
| Dependency installation | Completed and verified |
| Preliminary cryptographic diagnostics | Passed |
| Local TPM capability investigation | Completed |
| Cryptographic provider interface | Partial implementation |
| Authorization Authority service | Not implemented |
| Authorization Authority database | Not created |
| Permanent signing keys | Not created |
| Principal identity and enrollment service | Not implemented |
| Authority grant and delegation services | Not implemented |
| Approval service | Not implemented |
| Policy decision engine | Not implemented |
| Workspace authorization service | Not implemented |
| Independent execution enforcement | Not implemented |
| Dynamic agent orchestration integration | Not implemented |
| Audit and revocation integration | Not implemented |
| Full security acceptance | Pending |
| Stage 4 integration | Not authorized |

A passing test count or successful diagnostic run must not be represented as proof that an unimplemented service or security control exists.

The historical crypto test baseline of 104 passing unit tests is evidence for the existing tested crypto components only. It does not establish completion of the Authorization Authority, its identity and authority services, or full security acceptance.

---

## 10. Governing Rules and Principles

- Approved architectural decisions are binding until formally amended.
- Implementation shall not silently alter approved requirements.
- All security-sensitive changes shall be documented and tested.
- No unauthorized access or production modification is permitted.
- No agent may grant itself authority.
- No protected operation may proceed on an indeterminate authorization result.
- Identity, membership, task assignment, approval, delegation, and execution authority are distinct concepts.
- Approval does not automatically confer execution permission.
- Resource availability does not grant authorization.
- Workspace baseline permissions are minimum guarantees, not maximum ceilings.
- Nested workspace authority must remain within its governing hierarchy.
- Revocation must invalidate dependent authority as required by policy.
- Human and AI principals are evaluated under the same principal-neutral authorization framework.
- Additional human approval is required when law, policy, or explicit separation-of-duties requirements demand it.
- Audit records and security evidence must be preserved.
- No integration shall occur before the acceptance gate and explicit owner authorization.
- No implementation status shall be reported as complete without supporting evidence.
- Approved requirements shall not be silently weakened for convenience, performance, or implementation simplicity.

### Governing Mission

**We don't make the rules. We fix the code so that the machines follow the rules. Period.**

TERMINATOR exists to help build software that correctly implements applicable requirements. Its work is engineering, verification, and correction—not changing the rules or manipulating the people those rules are intended to protect.

**The people are the reason. The software is the machinery.**

---

**End of TARS-003 Authorization Authority Implementation Plan — Version 0.3**