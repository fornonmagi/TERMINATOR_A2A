
from enum import Enum


class CryptoErrorCode(str, Enum):
    PROVIDER_UNAVAILABLE = "PROVIDER_UNAVAILABLE"
    PROVIDER_NOT_TRUSTED = "PROVIDER_NOT_TRUSTED"
    UNSUPPORTED_ALGORITHM = "UNSUPPORTED_ALGORITHM"
    UNSUPPORTED_KEY_SIZE = "UNSUPPORTED_KEY_SIZE"
    KEY_NOT_FOUND = "KEY_NOT_FOUND"
    KEY_DISABLED = "KEY_DISABLED"
    KEY_REVOKED = "KEY_REVOKED"
    KEY_PURPOSE_MISMATCH = "KEY_PURPOSE_MISMATCH"
    PRIVATE_KEY_EXPORT_PROHIBITED = "PRIVATE_KEY_EXPORT_PROHIBITED"
    KEY_PROTECTION_UNVERIFIED = "KEY_PROTECTION_UNVERIFIED"
    SIGNING_FAILED = "SIGNING_FAILED"
    VERIFICATION_FAILED = "VERIFICATION_FAILED"
    CAPABILITY_CHECK_FAILED = "CAPABILITY_CHECK_FAILED"


class CryptoProviderError(Exception):
    """Base exception for cryptographic provider failures."""

    def __init__(
        self,
        code: CryptoErrorCode,
        message: str,
    ):
        self.code = code
        self.message = message
        super().__init__(f"{code.value}: {message}")


class ProviderUnavailableError(CryptoProviderError):
    def __init__(self, message="Cryptographic provider is unavailable."):
        super().__init__(
            CryptoErrorCode.PROVIDER_UNAVAILABLE,
            message,
        )


class ProviderNotTrustedError(CryptoProviderError):
    def __init__(self, message="Cryptographic provider is not trusted."):
        super().__init__(
            CryptoErrorCode.PROVIDER_NOT_TRUSTED,
            message,
        )


class UnsupportedAlgorithmError(CryptoProviderError):
    def __init__(self, message="Cryptographic algorithm is unsupported."):
        super().__init__(
            CryptoErrorCode.UNSUPPORTED_ALGORITHM,
            message,
        )


class UnsupportedKeySizeError(CryptoProviderError):
    def __init__(self, message="Requested RSA key size is unsupported."):
        super().__init__(
            CryptoErrorCode.UNSUPPORTED_KEY_SIZE,
            message,
        )


class KeyNotFoundError(CryptoProviderError):
    def __init__(self, message="Cryptographic key was not found."):
        super().__init__(
            CryptoErrorCode.KEY_NOT_FOUND,
            message,
        )


class KeyDisabledError(CryptoProviderError):
    def __init__(self, message="Cryptographic key is disabled."):
        super().__init__(
            CryptoErrorCode.KEY_DISABLED,
            message,
        )


class KeyRevokedError(CryptoProviderError):
    def __init__(self, message="Cryptographic key has been revoked."):
        super().__init__(
            CryptoErrorCode.KEY_REVOKED,
            message,
        )


class KeyPurposeMismatchError(CryptoProviderError):
    def __init__(self, message="Cryptographic key purpose does not match."):
        super().__init__(
            CryptoErrorCode.KEY_PURPOSE_MISMATCH,
            message,
        )


class PrivateKeyExportProhibitedError(CryptoProviderError):
    def __init__(self, message="Private-key export is prohibited."):
        super().__init__(
            CryptoErrorCode.PRIVATE_KEY_EXPORT_PROHIBITED,
            message,
        )


class KeyProtectionUnverifiedError(CryptoProviderError):
    def __init__(self, message="Required key protection could not be verified."):
        super().__init__(
            CryptoErrorCode.KEY_PROTECTION_UNVERIFIED,
            message,
        )


class SigningFailedError(CryptoProviderError):
    def __init__(self, message="Cryptographic signing operation failed."):
        super().__init__(
            CryptoErrorCode.SIGNING_FAILED,
            message,
        )


class VerificationFailedError(CryptoProviderError):
    def __init__(self, message="Cryptographic signature verification failed."):
        super().__init__(
            CryptoErrorCode.VERIFICATION_FAILED,
            message,
        )


class CapabilityCheckFailedError(CryptoProviderError):
    def __init__(self, message="Provider capability verification failed."):
        super().__init__(
            CryptoErrorCode.CAPABILITY_CHECK_FAILED,
            message,
        )
