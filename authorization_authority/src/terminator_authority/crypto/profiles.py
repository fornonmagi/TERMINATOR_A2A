
from .errors import (
    CapabilityCheckFailedError,
    KeyProtectionUnverifiedError,
    UnsupportedAlgorithmError,
    UnsupportedKeySizeError,
)
from .models import (
    Algorithm,
    CapabilityStatus,
    EnvironmentProfile,
    ExportPolicy,
    KeySpecification,
    ProtectionLevel,
    ProviderCapabilities,
    SigningMechanism,
)


DEVELOPMENT_KEY_SIZE = 2048
PRODUCTION_KEY_SIZE = 3072

DEVELOPMENT_PROTECTION_LEVELS = frozenset({
    ProtectionLevel.SOFTWARE_KSP,
    ProtectionLevel.TPM,
})

PRODUCTION_PROTECTION_LEVELS = frozenset({
    ProtectionLevel.TPM,
    ProtectionLevel.HSM,
    ProtectionLevel.MANAGED_HSM,
    ProtectionLevel.OTHER_APPROVED,
})


def _require_verified_status(status, description):
    if status is not CapabilityStatus.VERIFIED_SUPPORTED:
        raise CapabilityCheckFailedError(
            f"{description} is not verified as supported."
        )


def _require_supported_capability(
    capabilities,
    target,
    description,
    error_class,
):
    matching = [
        item
        for item in capabilities
        if item.target == target
    ]

    if not matching:
        raise CapabilityCheckFailedError(
            f"No capability evidence exists for {description}: {target}."
        )

    if len(matching) != 1:
        raise CapabilityCheckFailedError(
            f"Ambiguous capability evidence for {description}: {target}."
        )

    capability = matching[0]

    if capability.status is CapabilityStatus.VERIFIED_UNSUPPORTED:
        raise error_class(
            f"Provider does not support {description}: {target}."
        )

    if capability.status is not CapabilityStatus.VERIFIED_SUPPORTED:
        raise CapabilityCheckFailedError(
            f"Provider support for {description} is not verified: {target}."
        )

    if not capability.evidence or not capability.evidence.strip():
        raise CapabilityCheckFailedError(
            f"Verified evidence is missing for {description}: {target}."
        )


def validate_key_specification(
    key_spec: KeySpecification,
    provider_capabilities: ProviderCapabilities,
) -> None:
    """
    Validate a requested key specification against an approved
    environment profile and verified provider capabilities.

    Raises a typed cryptographic error when any requirement fails.

    This validates the requested specification and provider
    capabilities. It does not independently prove the properties
    of a key after creation.
    """

    if key_spec.export_policy is not ExportPolicy.NON_EXPORTABLE:
        raise KeyProtectionUnverifiedError(
            "Private keys must be non-exportable."
        )

    if key_spec.algorithm is not Algorithm.RS256:
        raise UnsupportedAlgorithmError(
            "Only RS256 is permitted by the approved profile."
        )

    if (
        key_spec.signing_mechanism
        is not SigningMechanism.RSA_PKCS1_V1_5_SHA256
    ):
        raise UnsupportedAlgorithmError(
            "The requested signing mechanism is not approved."
        )

    if key_spec.environment_profile is EnvironmentProfile.DEVELOPMENT:
        required_key_size = DEVELOPMENT_KEY_SIZE
        allowed_protection = DEVELOPMENT_PROTECTION_LEVELS

    elif key_spec.environment_profile is EnvironmentProfile.PRODUCTION:
        required_key_size = PRODUCTION_KEY_SIZE
        allowed_protection = PRODUCTION_PROTECTION_LEVELS

    else:
        raise CapabilityCheckFailedError(
            "Unknown cryptographic environment profile."
        )

    if key_spec.key_size_bits != required_key_size:
        raise UnsupportedKeySizeError(
            f"{key_spec.environment_profile.value} requires "
            f"RSA-{required_key_size}; "
            f"requested RSA-{key_spec.key_size_bits}."
        )

    if key_spec.protection_level not in allowed_protection:
        raise KeyProtectionUnverifiedError(
            f"Protection level {key_spec.protection_level.value} "
            f"is not permitted for {key_spec.environment_profile.value}."
        )

    _require_supported_capability(
        provider_capabilities.algorithms,
        key_spec.algorithm.value,
        "algorithm",
        UnsupportedAlgorithmError,
    )

    _require_supported_capability(
        provider_capabilities.rsa_key_sizes,
        str(key_spec.key_size_bits),
        "RSA key size",
        UnsupportedKeySizeError,
    )

    _require_supported_capability(
        provider_capabilities.signing_mechanisms,
        key_spec.signing_mechanism.value,
        "signing mechanism",
        UnsupportedAlgorithmError,
    )

    _require_supported_capability(
        provider_capabilities.protection_levels,
        key_spec.protection_level.value,
        "key protection level",
        KeyProtectionUnverifiedError,
    )

    _require_verified_status(
        provider_capabilities.private_key_protection,
        "Private-key protection",
    )

    _require_verified_status(
        provider_capabilities.non_exportable_keys,
        "Non-exportable key support",
    )

    _require_verified_status(
        provider_capabilities.persistent_keys,
        "Persistent-key support",
    )

    _require_verified_status(
        provider_capabilities.key_rotation,
        "Key rotation support",
    )

    _require_verified_status(
        provider_capabilities.availability,
        "Provider availability",
    )
