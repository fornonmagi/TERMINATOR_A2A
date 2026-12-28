
# TARS-003 Phase 1 — Trusted Provider Registry Design

**Document ID:** TARS-003-PHASE-1-TRUSTED-PROVIDER-REGISTRY-DESIGN  
**Version:** 0.1  
**Status:** APPROVED ARCHITECTURAL DIRECTION — IMPLEMENTATION NOT STARTED  
**Date:** 2026-11-12  
**Project:** TERMINATOR Authorization Authority

---

## 1. Purpose

This document defines the architecture of the Trusted Provider Registry for the TERMINATOR Authorization Authority.

The registry establishes which cryptographic providers are trusted for specific environments and permitted cryptographic purposes.

Provider discovery, provider identity, provider capability qualification, individual key qualification, and authorization to use a key are separate security decisions.

A provider shall never become trusted merely because Windows can open it, because it advertises a capability, or because its name matches an expected value.

## 2. Governing Principles

The registry shall enforce:

1. Default deny for unknown providers.
2. Explicit approval before provider use.
3. Separate development and production approval.
4. Stronger evidence requirements for production.
5. Independent approval and revocation for each environment.
6. No automatic trust based on provider discovery.
7. No automatic production approval based on development approval.
8. Evidence-based requalification when relevant provider identity or implementation properties change.
9. Centralized registry administration.
10. Append-only audit evidence for approval and trust lifecycle events.

## 3. Separation of Security Layers

The Authorization Authority shall distinguish four separate layers.

### Layer 1 — Provider identity

Establishes which provider was discovered.

Examples:

- Exact Windows CNG provider name.
- Provider implementation classification.
- Provider registration information.
- Provider binary identity and publisher evidence, where applicable.

Identity does not establish trust.

### Layer 2 — Provider trust and capability qualification

Establishes whether a provider is approved for a particular environment and whether its capabilities have sufficient evidence.

### Layer 3 — Individual key qualification

Establishes actual properties of a specific key, including:

- Algorithm.
- Key size.
- Signing mechanism.
- Key protection.
- Exportability.
- Persistence.
- Key purpose.

Provider approval does not automatically qualify every key created by that provider.

### Layer 4 — Authorization to use a key

Establishes whether an authenticated principal has permission to perform a particular operation using a qualified key.

Provider trust does not grant agent permissions.

## 4. Environment-Specific Approval

### 4.1 Mandatory separation

Every provider approval shall be associated with an explicit environment.

Supported initial environments:

- DEVELOPMENT
- PRODUCTION

A provider approved for DEVELOPMENT shall not be considered approved for PRODUCTION.

Production approval requires stronger evidence and explicit authorized approval.

### 4.2 Current provider qualification positions

The following are current engineering positions, not automatic approvals.

| Provider | Development | Production |
|---|---|---|
| Microsoft Software Key Storage Provider | Eligible for explicit approval | Prohibited |
| Microsoft Platform Crypto Provider | Eligible for explicit approval | Not qualified |
| Future HSM provider | Subject to qualification | Subject to stronger qualification |
| Future managed HSM provider | Subject to qualification | Subject to stronger qualification |

The Microsoft Platform Crypto Provider currently reports a maximum RSA key size of 2048 bits in the observed environment.

The production profile requires RSA-3072.

Consequently, the current local TPM provider has not qualified for the production profile.

The Software KSP is not an approved production substitute.

### 4.3 Independent environment records

Development and production approvals shall be stored independently.

Suspending development approval shall not automatically suspend production approval unless a global provider security event requires it.

Production suspension or revocation shall not automatically modify development approval unless explicitly required by policy.

A global emergency revocation shall override both environments.

## 5. Provider Identity Record

The provider identity record describes the discovered provider independently of its approvals.

Proposed fields:

| Field | Purpose |
|---|---|
| provider_id | Permanent internal identifier |
| provider_name | Exact provider name |
| provider_type | WINDOWS_CNG, HSM, MANAGED_CRYPTO_SERVICE, OTHER |
| implementation_classification | HARDWARE, SOFTWARE, MIXED, UNKNOWN |
| provider_registration_evidence | Evidence of provider registration |
| binary_identity | Relevant provider binary identity |
| binary_publisher | Publisher identity, where applicable |
| binary_signature_status | Signature verification result |
| observed_version | Provider or binary version, where available |
| first_observed_at_utc | First discovery timestamp |
| last_observed_at_utc | Most recent discovery timestamp |
| identity_status | ACTIVE, SUSPENDED, REVOKED, RETIRED |

A provider name alone shall not be sufficient to establish identity.

Where platform evidence is unavailable, the relevant identity property shall remain UNKNOWN.

## 6. Environment Approval Record

Each environment-specific approval shall be a separate record.

Proposed fields:

| Field | Purpose |
|---|---|
| approval_id | Unique approval identifier |
| provider_id | Associated provider identity |
| environment | DEVELOPMENT or PRODUCTION |
| approval_status | Current approval state |
| approved_provider_version | Qualified version or identity evidence |
| approved_capabilities | Explicitly qualified capabilities |
| approved_key_purposes | Permitted key purposes |
| evidence_reference | Supporting evidence identifiers |
| qualification_version | Qualification policy version |
| requested_by | Requesting principal |
| approved_by | Authorizing principal |
| approved_at_utc | Approval timestamp |
| expires_at_utc | Optional approval expiration |
| suspended_by | Suspending principal |
| suspension_reason | Suspension explanation |
| revoked_by | Revoking principal |
| revocation_reason | Revocation explanation |

Approval records shall not be silently overwritten.

Changes shall create auditable lifecycle events and preserve prior decisions.

## 7. Trust Lifecycle

Initial approval states:

- PENDING_REVIEW
- APPROVED
- SUSPENDED
- REVOKED
- RETIRED

### 7.1 PENDING_REVIEW

Provider discovered or submitted for review.

No protected cryptographic operations are authorized.

### 7.2 APPROVED

Provider explicitly approved for one particular environment and defined purposes.

Approval is limited to the qualified identity, capabilities, and scope.

### 7.3 SUSPENDED

Provider temporarily prohibited from use in the affected environment.

Suspension immediately prevents new protected operations.

Existing operations must stop at a safe authorization checkpoint.

### 7.4 REVOKED

Trust permanently withdrawn for the relevant approval record.

Revoked approvals cannot be restored by simply changing the status field.

Requalification and a new approval decision are required.

### 7.5 RETIRED

Provider no longer approved for new use.

Historical approval and audit records remain preserved.

## 8. Approval Authority

Provider discovery shall never grant approval.

Approval shall require an authenticated principal with the appropriate environment-specific administrative permission.

The central Authorization Authority shall validate the approval decision and record it.

Human and AI principals shall be evaluated using the same principal-neutral authorization policy.

Neither human nor AI status automatically grants provider-approval authority.

Production approval shall require independent review of the qualification evidence.

The person or agent requesting approval shall not be permitted to bypass the required approval controls.

## 9. Capability Qualification Evidence

Provider approval shall reference evidence appropriate to each capability.

### 9.1 Algorithm support

Evidence must establish actual algorithm recognition.

Algorithm recognition alone does not establish a complete approved signing operation.

### 9.2 Key-size support

Evidence must establish the actual requested key size through an approved qualification procedure.

An advertised size range is insufficient by itself.

### 9.3 Signing mechanism

Evidence must establish the approved signing mechanism and successful independent verification.

### 9.4 Protection level

Provider implementation classification shall not be accepted as proof of individual key protection.

Protection-level approval requires appropriate key-level evidence.

### 9.5 Non-exportability

A configured export policy is not automatically proof of effective non-exportability.

Evidence must distinguish:

- Export-policy configuration.
- Property readback.
- Actual export-operation behavior.
- Provider-specific enforcement.
- Attestation or other assurance evidence, where available.

Inconclusive evidence remains UNKNOWN.

### 9.6 Persistence

Evidence must establish that the required persistent-key behavior works under the approved provider and environment.

### 9.7 Key rotation

Provider capabilities shall be distinguished from Authorization Authority lifecycle responsibilities.

The provider may supply key-generation and key-management primitives.

The Authorization Authority remains responsible for its overall key rotation, approval, retirement, credential reissuance, and revocation workflow.

## 10. Provider Identity Changes and Requalification

Relevant provider identity or implementation changes shall trigger review.

Examples include:

- Provider binary replacement.
- Provider version changes.
- Publisher-signature changes.
- Provider registration changes.
- Implementation classification changes.
- Hardware or security-boundary changes.
- Relevant operating-system or provider configuration changes.

A material change shall invalidate or suspend affected qualification evidence until reviewed.

The registry shall not silently preserve production approval after an unexplained identity change.

## 11. Revocation and Emergency Controls

### 11.1 Environment-specific revocation

Development and production approvals shall be independently revocable.

### 11.2 Global emergency revocation

An authorized emergency action shall be able to prohibit provider use across all environments.

### 11.3 Fail-closed behavior

If current provider approval cannot be verified, protected cryptographic operations shall be denied.

If the registry or required evidence becomes unavailable, the system shall not fall back to an unapproved provider.

### 11.4 Audit requirements

All lifecycle actions shall record:

- Actor identity.
- Organization identity.
- Provider identity.
- Environment.
- Previous state.
- New state.
- Action.
- Reason.
- UTC timestamp.
- Supporting evidence reference.
- Authorization decision identifier.

## 12. Runtime Provider Eligibility

A provider shall be eligible for a requested operation only when all applicable checks succeed.

Required checks:

1. Provider identity is established.
2. A matching provider identity record exists.
3. The environment-specific approval exists.
4. Approval status is APPROVED.
5. The provider identity matches the qualified identity evidence.
6. The requested capability is verified.
7. The requested key purpose is permitted.
8. The individual key is independently qualified.
9. The requesting principal has permission for the operation.
10. Current revocation and policy status are available.

Any failed or indeterminate protected check results in denial.

## 13. Registry Administration

The registry shall be centrally controlled by the Authorization Authority.

Agents shall not directly modify registry records or database files.

Administrative operations shall use authorized service interfaces.

Registry administration shall include:

- Provider enrollment.
- Evidence submission.
- Development approval.
- Production approval.
- Suspension.
- Revocation.
- Retirement.
- Requalification.
- Evidence review.

All administrative operations shall be authorized, transactional, and auditable.

## 14. Storage and Integrity

The initial implementation may use SQLite behind the repository abstraction.

SQLite shall not be treated as a security boundary.

Requirements:

- Explicit transaction boundaries.
- Foreign-key enforcement.
- Controlled write access.
- Database integrity verification.
- Append-only approval history.
- Audit integration.
- Consistent backup and recovery.
- No direct agent database access.

The registry shall integrate with the previously approved audit architecture.

## 15. Security Acceptance Requirements

The implementation shall eventually test:

1. Unknown provider denied.
2. Unapproved provider denied.
3. Development approval does not grant production approval.
4. Production approval requires production-specific evidence.
5. Suspended provider denied.
6. Revoked provider denied.
7. Retired provider denied for new use.
8. Global emergency revocation overrides environment approval.
9. Provider identity mismatch causes denial.
10. Material provider change triggers requalification.
11. Unknown capability cannot satisfy a verified requirement.
12. Provider trust does not automatically qualify an individual key.
13. Provider approval does not grant agent permissions.
14. Registry modification without authorization is denied.
15. Registry or revocation unavailability fails closed.
16. Approval changes are atomic and auditable.
17. Concurrent approval and revocation cannot produce stale authorization.
18. Recovery preserves approval history and audit integrity.

Security acceptance shall include independent review.

## 16. Relationship to Existing Architecture

This design extends the approved TARS-003 architecture.

It does not replace:

- The central Authorization Authority.
- The cryptographic provider interface.
- The credential issuance framework.
- The principal identity framework.
- The central policy engine.
- The audit architecture.
- The approved separation-of-duties model.

Provider trust is one input to the overall authorization decision.

It does not independently grant permission to perform cryptographic operations.

## 17. Implementation Sequence

Recommended implementation order:

1. Finalize provider identity evidence requirements.
2. Define registry data models.
3. Define environment-specific approval models.
4. Define repository interface.
5. Define provider trust decision service.
6. Define authorized administrative workflows.
7. Integrate revocation checks.
8. Integrate audit events.
9. Implement unit tests.
10. Implement concurrency and recovery tests.
11. Complete threat-model review.
12. Complete independent security acceptance.

Stage 4 integration remains prohibited until the independent Authorization Authority has passed its required acceptance tests and explicit integration approval has been granted.

## 18. Approved Architectural Decision

Provider trust approval shall be environment-specific.

A provider may be eligible for development approval while explicitly prohibited or unqualified for production.

Production approval requires stronger qualification evidence and explicit authorized approval.

Development approval shall never imply production approval.

Discovery shall never automatically grant trust.

This decision is approved architectural direction and remains subject to implementation and acceptance testing.

---

## 19. Conclusion

The Trusted Provider Registry establishes a controlled boundary between discovering a cryptographic provider and trusting it for protected operations.

TERMINATOR shall not confuse provider availability with provider trust, provider trust with key qualification, or key qualification with authorization.

Every layer must independently establish its required evidence and authority.

**No provider is trusted merely because it exists. No key is trusted merely because a provider created it. No operation is permitted merely because a key exists.**

---

**End of Document**

**Document ID:** TARS-003-PHASE-1-TRUSTED-PROVIDER-REGISTRY-DESIGN  
**Version:** 0.1  
**Status:** Approved architectural direction — implementation not started
