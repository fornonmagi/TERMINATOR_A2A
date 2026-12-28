# TARS-002 — Cryptographic Deployment Profile Amendment

**Decision ID:** TARS-002-CRYPTO-002  
**Version:** 0.2  
**Approval Date:** November 11, 2026  
**Status:** APPROVED  
**Approved by:** Project Owner

## 1. Decision

The Cryptographic Deployment Profile Amendment, Version 0.2, is approved.

## 2. Approved Development Profile

- RSA-2048 with RS256 is permitted for isolated local development.
- Development private keys must be non-exportable.
- Development credentials must not be accepted as production trust anchors.

## 3. Approved Production Profile

- RSA-3072 with RS256 remains the production target.
- Private signing keys must use approved protected cryptographic custody.
- Credential-signing and audit-signing keys remain separate.
- Approved provider categories may include TPM, HSM, cloud-managed HSM, or another formally evaluated protected cryptographic service.

## 4. Provider Independence

The cryptographic architecture shall use a provider-independent interface.

Production deployment requires documented capability qualification of the actual intended environment.

## 5. No Silent Downgrade

If the production provider cannot satisfy the approved RSA-3072 requirements, production issuance and audit signing shall not begin.

Any alternative requires documented security review, formal change control, testing, independent review, and explicit approval.

## 6. Existing Decisions Preserved

All other approved TARS-002 security and authorization decisions remain in force, including:

- RFC 9068 access-token profile.
- RFC 8725 validation.
- Centralized credential signing authority.
- Principal-neutral authorization.
- Proof-of-possession.
- Immediate revocation and fail-closed authorization.
- Delegation attenuation.
- Separate audit-signing authority.
- Signed audit checkpoints.

## 7. Implementation Status

**Design:** Approved.

**Implementation:** Not yet implemented.

**Testing:** Local cryptographic diagnostics have been completed; full implementation acceptance testing remains outstanding.

**Stage 4 integration:** Not authorized by this decision.

## 8. Governing Principle

TERMINATOR shall adapt to verified deployment capabilities without compromising its approved security requirements.

No unsupported hardware assumptions and no silent cryptographic downgrades are permitted.