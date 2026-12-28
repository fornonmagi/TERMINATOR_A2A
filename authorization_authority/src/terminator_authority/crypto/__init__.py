"""TERMINATOR cryptographic provider framework."""

from .errors import (
    CryptoErrorCode,
    CryptoProviderError,
    ProviderUnavailableError,
    ProviderNotTrustedError,
    UnsupportedAlgorithmError,
    UnsupportedKeySizeError,
    KeyNotFoundError,
    KeyDisabledError,
    KeyRevokedError,
    KeyPurposeMismatchError,
    PrivateKeyExportProhibitedError,
    KeyProtectionUnverifiedError,
    SigningFailedError,
    VerificationFailedError,
    CapabilityCheckFailedError,
)

from .models import (
    Algorithm,
    KeyPurpose,
    EnvironmentProfile,
    ProviderType,
    SigningMechanism,
    ProtectionLevel,
    ExportPolicy,
    CapabilityStatus,
    KeyStatus,
    CapabilitySupport,
    ProviderCapabilities,
    KeySpecification,
    KeyMetadata,
)

from .provider import CryptographicProvider

from .profiles import validate_key_specification

__all__ = [
    "CryptoErrorCode",
    "CryptoProviderError",
    "ProviderUnavailableError",
    "ProviderNotTrustedError",
    "UnsupportedAlgorithmError",
    "UnsupportedKeySizeError",
    "KeyNotFoundError",
    "KeyDisabledError",
    "KeyRevokedError",
    "KeyPurposeMismatchError",
    "PrivateKeyExportProhibitedError",
    "KeyProtectionUnverifiedError",
    "SigningFailedError",
    "VerificationFailedError",
    "CapabilityCheckFailedError",
    "Algorithm",
    "KeyPurpose",
    "EnvironmentProfile",
    "ProviderType",
    "SigningMechanism",
    "ProtectionLevel",
    "ExportPolicy",
    "CapabilityStatus",
    "KeyStatus",
    "CapabilitySupport",
    "ProviderCapabilities",
    "KeySpecification",
    "KeyMetadata",
    "CryptographicProvider",
    "validate_key_specification",
]
