# TERMINATOR — Cryptographic Provider Interface Specification

**Document ID:** TARS-003-PHASE-1-CRYPTO  
**Version:** 0.1  
**Status:** PROPOSED — AWAITING REVIEW  
**Phase:** 1 — Windows Security and Key Management  
**Project:** Operation Digital Buddy / TERMINATOR

## 1. Purpose

Define a provider-independent interface for cryptographic key management and signing operations within the TERMINATOR Authorization Authority.

The interface shall separate cryptographic operations from the underlying hardware, operating system provider, or managed cryptographic service.

The Authorization Authority shall interact with a defined provider contract rather than directly depending on one specific TPM, HSM, cloud service, or cryptographic vendor.

## 2. Governing Requirements

The interface shall preserve the approved TARS-002 cryptographic decisions and TARS-002-CRYPTO-002 amendment.

Approved profiles:

**Local development**
- RSA-2048.
- RS256.
- Non-exportable private keys.
- Development-only trust configuration.

**Production target**
- RSA-3072.
- RS256.
- Protected private-key custody.
- Independently qualified cryptographic provider.

No automatic downgrade is permitted.

Credential-signing and audit-signing keys must remain separate.

## 3. Provider Architecture

The initial architecture shall contain:

1. Cryptographic Provider Interface.
2. Provider Capability Assessment.
3. Windows CNG Development Provider.
4. Future HSM Provider Adapter.
5. Future Managed Cryptographic Service Adapter.
6. Key Lifecycle Manager.
7. Cryptographic Profile Validator.

The interface shall not assume that the application server's physical TPM supports every approved key size.

Provider selection shall be explicit and controlled by configuration.

Unknown providers shall not be trusted automatically.

## 4. Required Interface Operations

Every provider adapter shall implement the applicable operations below.

### 4.1 Capability Discovery

`get_capabilities()`

Returns verified provider capabilities, including:

- Provider identifier.
- Provider type.
- Supported algorithms.
- Supported RSA key sizes.
- Signing mechanisms.
- Private-key protection capabilities.
- Non-exportability support.
- Persistent-key support.
- Key rotation capabilities.
- Provider availability.

Capabilities must reflect the actual provider, not merely advertised application configuration.

### 4.2 Key Creation

`create_key(key_spec)`

Creates a cryptographic key according to an explicitly approved key specification.

The specification must include:

- Key identifier.
- Key purpose.
- Algorithm.
- Key size.
- Signing mechanism.
- Required protection level.
- Export policy.
- Environment profile.

Private-key export shall be prohibited.

### 4.3 Signing

`sign(key_id, data)`

Performs a signing operation using the identified protected private key.

Requirements:

- The key must exist.
- The key must be enabled.
- The key purpose must permit the requested operation.
- The actual key parameters must match the approved profile.
- The provider must perform the private-key operation.
- Signing failures must be reported without exposing key material.

### 4.4 Signature Verification

`verify(public_key, data, signature)`

Verifies a digital signature using the approved algorithm and public key.

Verification must reject:

- Invalid signatures.
- Altered data.
- Unsupported algorithms.
- Invalid key parameters.
- Malformed public keys.

### 4.5 Public-Key Retrieval

`get_public_key(key_id)`

Returns the public portion of the identified key.

Private key material must never be returned.

### 4.6 Key Inspection

`get_key_metadata(key_id)`

Returns verified metadata:

- Key identifier.
- Provider identity.
- Algorithm.
- Actual key size.
- Key purpose.
- Creation time.
- Current status.
- Exportability status.
- Environment profile.

Where the provider cannot independently establish a required property, the result must be reported as unknown rather than assumed.

### 4.7 Key Lifecycle

The key lifecycle interface shall support:

- Enablement.
- Suspension.
- Retirement.
- Rotation.
- Replacement.
- Controlled deletion where authorized.

Deletion must require explicit authorization and an audit record.

A retired or revoked key must not continue signing new credentials or checkpoints.

Historical public keys may need to remain available for verification of previously signed records.

## 5. Key Purpose Separation

The initial implementation shall recognize separate key purposes:

- `credential_signing`
- `audit_signing`
- `agent_identity`

Each key shall have one explicitly assigned purpose.

Credential-signing keys shall not be reused for audit checkpoint signing.

Agent identity keys shall not be reused as central Authorization Authority signing keys.

## 6. Provider Qualification

Before a provider is accepted for a cryptographic profile, the qualification process must verify:

1. Provider identity.
2. Actual supported key size.
3. Actual signing and verification behavior.
4. Private-key protection.
5. Non-exportability.
6. Access-control enforcement.
7. Persistent-key behavior.
8. Key lifecycle behavior.
9. Error and failure handling.
10. Compatibility with the approved cryptographic profile.

Production qualification must be performed against the actual intended deployment provider.

The current workstation's RSA-2048 provider limitation shall not be generalized to other environments.

## 7. Profile Enforcement

The profile validator shall compare the requested key specification against verified provider capabilities.

For local development:

- RSA-2048 is permitted.
- RSA-3072 may be used if independently supported and approved.
- Development keys must remain separate from production trust.

For production:

- RSA-3072 is required.
- RSA-2048 is rejected.
- Unknown key size is rejected.
- Unsupported signing mechanisms are rejected.
- Unverified private-key protection is rejected.

No fallback algorithm or key-size substitution is permitted.

## 8. Failure Handling

The interface shall use explicit, typed error conditions.

Initial error categories:

- `PROVIDER_UNAVAILABLE`
- `PROVIDER_NOT_TRUSTED`
- `UNSUPPORTED_ALGORITHM`
- `UNSUPPORTED_KEY_SIZE`
- `KEY_NOT_FOUND`
- `KEY_DISABLED`
- `KEY_REVOKED`
- `KEY_PURPOSE_MISMATCH`
- `PRIVATE_KEY_EXPORT_PROHIBITED`
- `KEY_PROTECTION_UNVERIFIED`
- `SIGNING_FAILED`
- `VERIFICATION_FAILED`
- `CAPABILITY_CHECK_FAILED`

Failure to verify a required security property shall prevent the affected protected operation.

The service must not silently select a weaker provider or cryptographic profile.

## 9. Configuration and Trust

Provider configuration shall be explicit, versioned, and auditable.

The service shall not:

- Automatically trust an unknown provider.
- Automatically downgrade key size.
- Automatically change algorithms.
- Export protected private keys for convenience.
- Treat configuration claims as proof of actual hardware capability.

Agents shall not have direct access to the central private signing keys or unrestricted provider-management operations.

## 10. Acceptance Requirements

Before this interface is accepted:

- The interface contract must have unit tests.
- Provider capability reporting must be tested.
- Actual key-size verification must be tested.
- Private-key non-exportability must be tested.
- Signing and verification must be tested.
- Incorrect key-purpose use must be rejected.
- Unsupported production key sizes must fail closed.
- Provider failure must not trigger downgrade.
- Key rotation and retirement must be tested.
- Error conditions must be deterministic and auditable.

## 11. Implementation Sequence

1. Finalize and approve this specification.
2. Define Python interface contracts and data structures.
3. Implement the Windows CNG development adapter.
4. Implement capability discovery.
5. Implement profile validation.
6. Implement protected key creation and signing.
7. Implement key metadata and lifecycle operations.
8. Build unit and security tests.
9. Evaluate future HSM and managed-provider adapters independently.

No permanent production signing keys shall be created during initial interface development.

## 12. Status

**Architecture:** Proposed.

**Specification:** Awaiting project-owner approval.

**Implementation:** Not started.

**Acceptance testing:** Not started.

**Stage 4 integration:** Not authorized.

---

**Governing principle:**

The Authorization Authority must know what cryptographic provider it is using, what that provider can actually do, and whether the resulting key satisfies the approved security profile.

If it cannot prove those things, it must not pretend.