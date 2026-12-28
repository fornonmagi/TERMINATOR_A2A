
import sys

import pytest

sys.path.insert(
    0,
    r"D:\Terminator_A2A\authorization_authority\src",
)

from terminator_authority.crypto.errors import (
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


@pytest.mark.parametrize(
    "error_class, expected_code",
    [
        (ProviderUnavailableError, CryptoErrorCode.PROVIDER_UNAVAILABLE),
        (ProviderNotTrustedError, CryptoErrorCode.PROVIDER_NOT_TRUSTED),
        (UnsupportedAlgorithmError, CryptoErrorCode.UNSUPPORTED_ALGORITHM),
        (UnsupportedKeySizeError, CryptoErrorCode.UNSUPPORTED_KEY_SIZE),
        (KeyNotFoundError, CryptoErrorCode.KEY_NOT_FOUND),
        (KeyDisabledError, CryptoErrorCode.KEY_DISABLED),
        (KeyRevokedError, CryptoErrorCode.KEY_REVOKED),
        (KeyPurposeMismatchError, CryptoErrorCode.KEY_PURPOSE_MISMATCH),
        (
            PrivateKeyExportProhibitedError,
            CryptoErrorCode.PRIVATE_KEY_EXPORT_PROHIBITED,
        ),
        (
            KeyProtectionUnverifiedError,
            CryptoErrorCode.KEY_PROTECTION_UNVERIFIED,
        ),
        (SigningFailedError, CryptoErrorCode.SIGNING_FAILED),
        (VerificationFailedError, CryptoErrorCode.VERIFICATION_FAILED),
        (
            CapabilityCheckFailedError,
            CryptoErrorCode.CAPABILITY_CHECK_FAILED,
        ),
    ],
)
def test_exception_has_correct_error_code(error_class, expected_code):
    error = error_class()

    assert isinstance(error, CryptoProviderError)
    assert error.code is expected_code
    assert expected_code.value in str(error)


def test_custom_error_message_is_preserved():
    error = ProviderUnavailableError("Test provider is offline.")

    assert error.message == "Test provider is offline."
    assert "Test provider is offline." in str(error)


def test_exception_can_be_caught_by_base_class():
    with pytest.raises(CryptoProviderError) as captured:
        raise KeyRevokedError()

    assert captured.value.code is CryptoErrorCode.KEY_REVOKED
