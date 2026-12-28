
import sys
from datetime import datetime

import pytest

sys.path.insert(
    0,
    r"D:\Terminator_A2A\authorization_authority\src",
)

from terminator_authority.crypto.models import (
    Algorithm,
    CapabilityStatus,
    EnvironmentProfile,
    ExportPolicy,
    KeyPurpose,
    KeySpecification,
    ProtectionLevel,
    ProviderCapabilities,
    ProviderType,
    SigningMechanism,
)


def make_key(key_size, profile, export_policy=ExportPolicy.NON_EXPORTABLE):
    return KeySpecification(
        key_id="test-key",
        purpose=KeyPurpose.CREDENTIAL_SIGNING,
        algorithm=Algorithm.RS256,
        key_size_bits=key_size,
        signing_mechanism=SigningMechanism.RSA_PKCS1_V1_5_SHA256,
        protection_level=ProtectionLevel.TPM,
        export_policy=export_policy,
        environment_profile=profile,
    )


def test_rsa_2048_development_specification():
    key = make_key(2048, EnvironmentProfile.DEVELOPMENT)
    assert key.key_size_bits == 2048


def test_rsa_3072_production_specification():
    key = make_key(3072, EnvironmentProfile.PRODUCTION)
    assert key.key_size_bits == 3072


def test_exportable_private_key_rejected():
    with pytest.raises(ValueError):
        make_key(
            2048,
            EnvironmentProfile.DEVELOPMENT,
            ExportPolicy.EXPORTABLE,
        )


def test_invalid_key_size_rejected():
    with pytest.raises(ValueError):
        make_key(0, EnvironmentProfile.DEVELOPMENT)


def test_timezone_naive_provider_timestamp_rejected():
    with pytest.raises(ValueError):
        ProviderCapabilities(
            provider_id="test-provider",
            provider_type=ProviderType.WINDOWS_CNG,
            algorithms=(),
            rsa_key_sizes=(),
            signing_mechanisms=(),
            protection_levels=(),
            private_key_protection=CapabilityStatus.UNKNOWN,
            non_exportable_keys=CapabilityStatus.UNKNOWN,
            persistent_keys=CapabilityStatus.UNKNOWN,
            key_rotation=CapabilityStatus.UNKNOWN,
            availability=CapabilityStatus.UNKNOWN,
            observed_at_utc=datetime.now(),
        )
