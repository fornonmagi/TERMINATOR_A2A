
import sys
from dataclasses import replace
from datetime import datetime, timezone

import pytest

sys.path.insert(
    0,
    r"D:\Terminator_A2A\authorization_authority\src",
)

from terminator_authority.crypto.errors import (
    CapabilityCheckFailedError,
    KeyProtectionUnverifiedError,
    UnsupportedKeySizeError,
)
from terminator_authority.crypto.models import (
    Algorithm,
    CapabilityStatus,
    CapabilitySupport,
    EnvironmentProfile,
    ExportPolicy,
    KeyPurpose,
    KeySpecification,
    ProtectionLevel,
    ProviderCapabilities,
    ProviderType,
    SigningMechanism,
)
from terminator_authority.crypto.profiles import (
    validate_key_specification,
)


def make_key(key_size, profile, protection):
    return KeySpecification(
        key_id="test-key",
        purpose=KeyPurpose.CREDENTIAL_SIGNING,
        algorithm=Algorithm.RS256,
        key_size_bits=key_size,
        signing_mechanism=SigningMechanism.RSA_PKCS1_V1_5_SHA256,
        protection_level=protection,
        export_policy=ExportPolicy.NON_EXPORTABLE,
        environment_profile=profile,
    )


def make_capabilities():
    verified = CapabilityStatus.VERIFIED_SUPPORTED

    return ProviderCapabilities(
        provider_id="test-provider",
        provider_type=ProviderType.HSM,
        algorithms=(
            CapabilitySupport("RS256", verified, "Test verification"),
        ),
        rsa_key_sizes=(
            CapabilitySupport("2048", verified, "Test verification"),
            CapabilitySupport("3072", verified, "Test verification"),
        ),
        signing_mechanisms=(
            CapabilitySupport(
                "rsa_pkcs1_v1_5_sha256",
                verified,
                "Test verification",
            ),
        ),
        protection_levels=(
            CapabilitySupport("software_ksp", verified, "Test verification"),
            CapabilitySupport("hsm", verified, "Test verification"),
        ),
        private_key_protection=verified,
        non_exportable_keys=verified,
        persistent_keys=verified,
        key_rotation=verified,
        availability=verified,
        observed_at_utc=datetime.now(timezone.utc),
    )


def test_valid_development_profile():
    key = make_key(
        2048,
        EnvironmentProfile.DEVELOPMENT,
        ProtectionLevel.SOFTWARE_KSP,
    )

    validate_key_specification(key, make_capabilities())


def test_valid_production_profile():
    key = make_key(
        3072,
        EnvironmentProfile.PRODUCTION,
        ProtectionLevel.HSM,
    )

    validate_key_specification(key, make_capabilities())


def test_rsa_2048_rejected_for_production():
    key = make_key(
        2048,
        EnvironmentProfile.PRODUCTION,
        ProtectionLevel.HSM,
    )

    with pytest.raises(UnsupportedKeySizeError):
        validate_key_specification(key, make_capabilities())


def test_rsa_3072_rejected_for_development_profile():
    key = make_key(
        3072,
        EnvironmentProfile.DEVELOPMENT,
        ProtectionLevel.SOFTWARE_KSP,
    )

    with pytest.raises(UnsupportedKeySizeError):
        validate_key_specification(key, make_capabilities())


def test_advertised_only_algorithm_rejected():
    key = make_key(
        2048,
        EnvironmentProfile.DEVELOPMENT,
        ProtectionLevel.SOFTWARE_KSP,
    )

    capabilities = make_capabilities()

    altered = replace(
        capabilities,
        algorithms=(
            CapabilitySupport(
                "RS256",
                CapabilityStatus.ADVERTISED_ONLY,
                "Provider advertisement only",
            ),
        ),
    )

    with pytest.raises(CapabilityCheckFailedError):
        validate_key_specification(key, altered)


def test_unknown_key_size_capability_rejected():
    key = make_key(
        3072,
        EnvironmentProfile.PRODUCTION,
        ProtectionLevel.HSM,
    )

    capabilities = make_capabilities()

    altered = replace(
        capabilities,
        rsa_key_sizes=(
            CapabilitySupport(
                "3072",
                CapabilityStatus.UNKNOWN,
                None,
            ),
        ),
    )

    with pytest.raises(CapabilityCheckFailedError):
        validate_key_specification(key, altered)


def test_missing_capability_evidence_rejected():
    key = make_key(
        2048,
        EnvironmentProfile.DEVELOPMENT,
        ProtectionLevel.SOFTWARE_KSP,
    )

    capabilities = make_capabilities()

    altered = replace(
        capabilities,
        algorithms=(
            CapabilitySupport(
                "RS256",
                CapabilityStatus.VERIFIED_SUPPORTED,
                None,
            ),
        ),
    )

    with pytest.raises(CapabilityCheckFailedError):
        validate_key_specification(key, altered)


def test_missing_protection_level_evidence_rejected():
    key = make_key(
        3072,
        EnvironmentProfile.PRODUCTION,
        ProtectionLevel.TPM,
    )

    with pytest.raises(CapabilityCheckFailedError):
        validate_key_specification(key, make_capabilities())


def test_unverified_non_exportable_support_rejected():
    key = make_key(
        2048,
        EnvironmentProfile.DEVELOPMENT,
        ProtectionLevel.SOFTWARE_KSP,
    )

    capabilities = make_capabilities()

    altered = replace(
        capabilities,
        non_exportable_keys=CapabilityStatus.ADVERTISED_ONLY,
    )

    with pytest.raises(CapabilityCheckFailedError):
        validate_key_specification(key, altered)

def test_verified_unsupported_protection_level_rejected():
    key = make_key(
        3072,
        EnvironmentProfile.PRODUCTION,
        ProtectionLevel.TPM,
    )

    capabilities = make_capabilities()

    altered = replace(
        capabilities,
        protection_levels=(
            CapabilitySupport(
                "tpm",
                CapabilityStatus.VERIFIED_UNSUPPORTED,
                "Provider explicitly reports TPM unsupported",
            ),
        ),
    )

    with pytest.raises(KeyProtectionUnverifiedError):
        validate_key_specification(key, altered)