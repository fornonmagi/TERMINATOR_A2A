
# TARS-003 Phase 1 — Windows CNG Capability Discovery Record

**Document ID:** TARS-003-PHASE-1-CAPABILITY-DISCOVERY-RECORD  
**Version:** 0.1  
**Status:** IMPLEMENTATION MILESTONE — ENGINEERING REVIEW REQUIRED  
**Date:** 2026-11-12  
**Project:** TERMINATOR Authorization Authority  
**Related specification:** TARS-003 Phase 1 Cryptographic Provider Interface Specification v0.1

---

## 1. Purpose

This document records the implementation and initial testing of the read-only Windows Cryptography API: Next Generation (CNG) provider-discovery module.

The purpose of this module is to inspect Windows CNG providers, collect provider-level observations, and represent those observations using the Authorization Authority's existing structured capability model.

This implementation establishes a foundation for provider qualification.

It does not establish production cryptographic readiness.

The distinction between provider-level observations and actual cryptographic key properties is mandatory.

## 2. Implementation Location

Project root:

`D:\Terminator_A2A\authorization_authority`

Implementation:

`src\terminator_authority\crypto\windows_cng_capabilities.py`

Tests:

`tests\unit\test_windows_cng_capabilities.py`

Related existing modules:

- `models.py`
- `errors.py`
- `provider.py`
- `profiles.py`
- `windows_cng.py`

No changes to the Stage 4 runtime or its databases were part of this work.

## 3. Implemented Functionality

### 3.1 Provider opening and cleanup

The module uses Windows CNG functions through `ncrypt.dll`.

Implemented operations:

- `NCryptOpenStorageProvider`
- `NCryptFreeObject`
- `NCryptIsAlgSupported`
- `NCryptGetProperty`

Provider handles are opened for inspection and released afterward.

The module does not create, delete, or modify cryptographic keys.

### 3.2 Provider implementation classification

The module queries the provider implementation property:

`Impl Type`

Recognized flags:

| Flag | Value | Meaning |
|---|---:|---|
| Hardware | 0x00000001 | Hardware implementation |
| Software | 0x00000002 | Software implementation |
| Removable | 0x00000008 | Removable implementation |
| Hardware RNG | 0x00000020 | Hardware random-number generator |
| Virtual isolation | 0x00000040 | Virtual isolation |

Classification:

- HARDWARE
- SOFTWARE
- MIXED
- UNKNOWN

Classification is based on provider-level flags.

It is not proof of the protection properties of an individual key.

### 3.3 Structured capability reporting

The module implements:

`discover_capabilities()`

It returns the existing `ProviderCapabilities` dataclass.

The report includes:

- Provider identifier
- Provider type
- Algorithm observations
- RSA key-size observations
- Signing-mechanism observations
- Protection-level observations
- Private-key protection status
- Non-exportability status
- Persistent-key status
- Key-rotation status
- Point-in-time availability status
- UTC observation timestamp

The implementation uses the existing `CapabilitySupport` and `CapabilityStatus` models.

### 3.4 Conservative capability reporting

The implementation distinguishes algorithm recognition from complete signing qualification.

A successful RSA algorithm query does not prove RS256 signing support.

The initial report uses the following classifications:

| Capability | Initial status |
|---|---|
| RSA algorithm recognition | Verified supported or verified unsupported, based on query |
| RS256 | Unknown |
| RSA-2048 | Unknown |
| RSA-3072 | Unknown |
| RSA PKCS1v1.5 with SHA-256 | Unknown |
| TPM protection | Unknown |
| Software KSP key protection | Unknown |
| Private-key protection | Unknown |
| Non-exportability | Unknown |
| Persistent keys | Unknown |
| Key rotation | Unknown |
| Availability | Verified for the successful inspection only |

Unknown capabilities are not promoted to verified support.

## 4. Observed Windows Provider Results

The module was executed against both providers on the local Windows workstation.

### 4.1 Microsoft Software Key Storage Provider

Observed:

- Implementation flags: `0x00000002`
- Hardware: False
- Software: True
- Classification: SOFTWARE

### 4.2 Microsoft Platform Crypto Provider

Observed:

- Implementation flags: `0x00000001`
- Hardware: True
- Software: False
- Classification: HARDWARE

These results agree with earlier provider-level inspection.

The Platform Crypto Provider classification does not establish individual key TPM protection or non-exportability.

## 5. Existing TPM Qualification Evidence

Previous diagnostic investigation established:

- Microsoft Platform Crypto Provider successfully created and used RSA-2048 test keys.
- RSA-2048 SHA-256 / PKCS1v1.5 signing and independent verification succeeded.
- Modified-message verification failed as expected.
- An RSA-3072 creation attempt was rejected by the provider.
- The provider's reported RSA length range had a maximum of 2048 bits.
- A persistent RSA-2048 test key was created and subsequently deleted.
- Export-policy configuration and readback were examined.
- A private-key export query returned `NTE_BAD_TYPE`, which was inconclusive.
- An attempt to enable export permission returned `NTE_NOT_SUPPORTED`.

These results do not establish definitive key-level non-exportability or TPM attestation.

The diagnostic key was deleted after inspection.

No production keys were created.

## 6. Unit-Test Evidence

The dedicated test module is:

`tests\unit\test_windows_cng_capabilities.py`

The final reported test result:

`26 passed in 0.09s`

The complete unit-test suite produced:

`74 passed in 0.14s`

### 6.1 Tested areas

- Provider-name validation.
- Hardware classification.
- Software classification.
- Mixed classification.
- Unknown classification.
- UTC timestamp handling.
- Algorithm input validation.
- Non-Windows rejection.
- Provider cleanup.
- Structured capability report generation.
- RSA versus RS256 distinction.
- Unknown RSA key-size reporting.
- Unknown protection-level reporting.
- Point-in-time availability reporting.
- Unsupported RSA reporting.
- Simulated provider-open failure.
- Simulated provider-property failure.
- Simulated unexpected algorithm-query error.
- Simulated provider-handle cleanup failure.

### 6.2 Evidence limitations

Some Windows API boundary tests use simulated API responses.

They verify application behavior under those simulated conditions.

They do not constitute exhaustive testing of real Windows CNG failure paths.

The unit-test results are not full security acceptance results.

## 7. Security Boundaries and Limitations

### 7.1 Provider identity

The current `provider_id` is the supplied provider name.

A trusted-provider registry and explicit provider identity verification have not yet been implemented.

The supplied name must not be treated as independently authenticated provider identity.

### 7.2 Provider classification

The `Impl Type` property provides provider-level classification.

It does not prove:

- Individual key protection.
- TPM key residency.
- Private-key non-exportability.
- Hardware attestation.
- Key isolation.
- Production security qualification.

### 7.3 Key-size qualification

The structured report intentionally leaves RSA-2048 and RSA-3072 unknown.

Actual key-size qualification requires separate evidence.

The earlier TPM investigation is relevant diagnostic evidence but is not automatically imported as a verified capability in this report.

### 7.4 Signing qualification

RSA algorithm recognition is not equivalent to RS256 signing qualification.

The complete signing operation must be tested using the approved mechanism and appropriate evidence.

### 7.5 Availability

The current availability status represents successful completion of provider inspection at a particular point in time.

It is not a guarantee of future availability, continuous operation, or service health.

### 7.6 Key rotation

The current provider capability model includes a key-rotation field.

However, key rotation is primarily an Authorization Authority lifecycle responsibility.

A provider may supply the underlying key-management primitives without independently implementing the complete Authorization Authority rotation process.

This separation requires further architectural review.

## 8. Outstanding Engineering Requirements

The following items remain open.

### 8.1 Trusted-provider registry

Design and implement:

- Exact provider identity records.
- Approved provider types.
- Provider trust status.
- Environment-specific provider approval.
- Explicit rejection of unknown providers.
- Evidence supporting provider qualification.

### 8.2 Key-level qualification

Design a separate qualification process for:

- Actual RSA key size.
- Actual signing mechanism.
- Key persistence.
- Private-key protection.
- Export-policy configuration.
- Export-policy enforcement.
- Provider-specific security properties.
- Attestation where available.

Provider classification alone must never satisfy these requirements.

### 8.3 Provider versus Authorization Authority responsibilities

Review the separation between:

- Provider capabilities.
- Key lifecycle management.
- Authorization Authority key rotation.
- Credential reissuance.
- Key retirement and revocation.

The provider interface must not claim responsibility for higher-level lifecycle operations it does not independently perform.

### 8.4 Profile-validator review

Review `profiles.py` to determine whether provider capability requirements and Authorization Authority lifecycle requirements should be evaluated separately.

The current validator requires verified support for:

- Algorithm.
- RSA key size.
- Signing mechanism.
- Protection level.
- Private-key protection.
- Non-exportability.
- Persistence.
- Key rotation.
- Availability.

This is an outstanding architectural review item, not an approved change.

### 8.5 Independent acceptance

Before production qualification:

- Complete the provider trust design.
- Complete key-level qualification.
- Complete threat-model review.
- Test failure and recovery behavior.
- Review evidence independently.
- Complete the approved security acceptance tests.

## 9. Operational Restrictions

Until qualification and authorization are complete:

- No production signing keys may be created.
- No provider may be declared production-qualified based solely on this discovery module.
- No TPM protection claim may be inferred solely from provider classification.
- No private-key non-exportability claim may be inferred solely from provider classification.
- No silent fallback from a production provider to Software KSP is permitted.
- No Stage 4 integration is authorized by this milestone.

## 10. Implementation Status

| Component | Status |
|---|---|
| Windows CNG provider opening | Implemented |
| Provider implementation-property inspection | Implemented |
| Hardware/software classification | Implemented |
| RSA algorithm recognition | Implemented |
| Structured capability reporting | Implemented |
| Conservative unknown-status handling | Implemented |
| Unit tests | 74 passing across suite |
| Trusted-provider registry | Not implemented |
| Key-level qualification | Not implemented |
| Production provider approval | Not established |
| Stage 4 integration | Not authorized |

## 11. Conclusion

The read-only Windows CNG capability-discovery foundation has been implemented and tested.

The module provides structured provider-level observations while preserving uncertainty about unverified key properties.

This is an engineering foundation, not a production security certification.

The next implementation milestone is the trusted-provider identity and qualification design, followed by a separate key-level qualification process.

The governing requirement remains:

**No security property shall be represented as verified without evidence appropriate to that property.**

---

**End of Document**

**Document:** TARS-003-PHASE-1-CAPABILITY-DISCOVERY-RECORD-v0.1  
**Version:** 0.1  
**Status:** Implementation milestone — engineering review required
