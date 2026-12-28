
"""Temporary Windows CNG RSA key-size qualification.

Creates ephemeral RSA keys, verifies their actual key size,
and releases their handles.

No persistent keys are created. No private keys are exported.
"""

import ctypes
import os
from ctypes import wintypes

from .windows_cng import (
    WindowsCNGProviderSession,
    SOFTWARE_KEY_STORAGE_PROVIDER,
)
from .errors import (
    ProviderUnavailableError,
    UnsupportedAlgorithmError,
    UnsupportedKeySizeError,
)


ERROR_SUCCESS = 0

NCRYPT_LENGTH_PROPERTY = "Length"
RSA_ALGORITHM = "RSA"

NTE_BAD_ALGID = 0x80090008
NTE_NOT_SUPPORTED = 0x80090029
NTE_INVALID_PARAMETER = 0x80090027

SUPPORTED_DIAGNOSTIC_SIZES = (2048, 3072)


def _status_text(status: int) -> str:
    return f"0x{status & 0xFFFFFFFF:08X}"


def probe_rsa_key_size(
    provider_name: str,
    requested_key_size_bits: int,
) -> dict:
    """Create and inspect one temporary RSA key.

    The key name is NULL, requesting an ephemeral key.
    The key handle is released before the provider session closes.
    """

    if os.name != "nt":
        raise ProviderUnavailableError(
            "Windows CNG is available only on Windows."
        )

    if requested_key_size_bits not in SUPPORTED_DIAGNOSTIC_SIZES:
        raise ValueError(
            "Diagnostic key size must be 2048 or 3072 bits."
        )

    session = WindowsCNGProviderSession(provider_name)

    key_handle = ctypes.c_void_p()
    result = None
    cleanup_status = ERROR_SUCCESS
    cleanup_error = None

    try:
        session.open()
        provider_handle = session._handle
        library = session._library

        create_key = library.NCryptCreatePersistedKey
        create_key.restype = wintypes.DWORD
        create_key.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_void_p),
            wintypes.LPCWSTR,
            wintypes.LPCWSTR,
            wintypes.DWORD,
            wintypes.DWORD,
        ]

        set_property = library.NCryptSetProperty
        set_property.restype = wintypes.DWORD
        set_property.argtypes = [
            ctypes.c_void_p,
            wintypes.LPCWSTR,
            ctypes.POINTER(ctypes.c_ubyte),
            wintypes.DWORD,
            wintypes.DWORD,
        ]

        finalize_key = library.NCryptFinalizeKey
        finalize_key.restype = wintypes.DWORD
        finalize_key.argtypes = [
            ctypes.c_void_p,
            wintypes.DWORD,
        ]

        get_property = library.NCryptGetProperty
        get_property.restype = wintypes.DWORD
        get_property.argtypes = [
            ctypes.c_void_p,
            wintypes.LPCWSTR,
            ctypes.POINTER(ctypes.c_ubyte),
            wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD),
            wintypes.DWORD,
        ]

        free_object = library.NCryptFreeObject
        free_object.restype = wintypes.DWORD
        free_object.argtypes = [ctypes.c_void_p]

        if not session.is_algorithm_supported(RSA_ALGORITHM):
            raise UnsupportedAlgorithmError(
                f"Provider does not support RSA: {provider_name}"
            )

        # A NULL key name requests an ephemeral, non-persisted key.
        status = create_key(
            provider_handle,
            ctypes.byref(key_handle),
            RSA_ALGORITHM,
            None,
            0,
            0,
        )

        if status != ERROR_SUCCESS:
            if status in (NTE_BAD_ALGID, NTE_NOT_SUPPORTED):
                raise UnsupportedAlgorithmError(
                    "Provider could not create an RSA key. "
                    f"Windows status: {_status_text(status)}"
                )

            raise ProviderUnavailableError(
                "NCryptCreatePersistedKey failed. "
                f"Windows status: {_status_text(status)}"
            )

        if not key_handle.value:
            raise ProviderUnavailableError(
                "Windows returned success without a valid key handle."
            )

        requested_size = wintypes.DWORD(
            requested_key_size_bits
        )

        requested_size_buffer = ctypes.cast(
            ctypes.byref(requested_size),
            ctypes.POINTER(ctypes.c_ubyte),
        )

        status = set_property(
            key_handle,
            NCRYPT_LENGTH_PROPERTY,
            requested_size_buffer,
            ctypes.sizeof(requested_size),
            0,
        )

        if status != ERROR_SUCCESS:
            if status == NTE_INVALID_PARAMETER:
                raise UnsupportedKeySizeError(
                    f"Provider rejected RSA-{requested_key_size_bits} "
                    f"while setting key size. "
                    f"Windows status: {_status_text(status)}"
                )

            if status in (NTE_BAD_ALGID, NTE_NOT_SUPPORTED):
                raise UnsupportedKeySizeError(
                    f"Provider does not support requested RSA-"
                    f"{requested_key_size_bits}. "
                    f"Windows status: {_status_text(status)}"
                )

            raise ProviderUnavailableError(
                "NCryptSetProperty failed while setting RSA key size. "
                f"Windows status: {_status_text(status)}"
            )

        status = finalize_key(key_handle, 0)

        if status != ERROR_SUCCESS:
            if status in (
                NTE_INVALID_PARAMETER,
                NTE_BAD_ALGID,
                NTE_NOT_SUPPORTED,
            ):
                raise UnsupportedKeySizeError(
                    f"Provider could not finalize RSA-"
                    f"{requested_key_size_bits}. "
                    f"Windows status: {_status_text(status)}"
                )

            raise ProviderUnavailableError(
                "NCryptFinalizeKey failed. "
                f"Windows status: {_status_text(status)}"
            )

        actual_size = wintypes.DWORD()
        actual_size_length = wintypes.DWORD()

        actual_size_buffer = ctypes.cast(
            ctypes.byref(actual_size),
            ctypes.POINTER(ctypes.c_ubyte),
        )

        status = get_property(
            key_handle,
            NCRYPT_LENGTH_PROPERTY,
            actual_size_buffer,
            ctypes.sizeof(actual_size),
            ctypes.byref(actual_size_length),
            0,
        )

        if status != ERROR_SUCCESS:
            raise ProviderUnavailableError(
                "NCryptGetProperty failed while reading actual key size. "
                f"Windows status: {_status_text(status)}"
            )

        if actual_size_length.value != ctypes.sizeof(actual_size):
            raise ProviderUnavailableError(
                "Windows returned an unexpected RSA key-size property length."
            )

        result = {
            "provider": provider_name,
            "algorithm": RSA_ALGORITHM,
            "requested_key_size_bits": requested_key_size_bits,
            "actual_key_size_bits": actual_size.value,
            "key_size_matches": (
                actual_size.value == requested_key_size_bits
            ),
            "ephemeral_key": True,
            "private_key_exported": False,
        }

    finally:
        # Release the temporary key before closing its provider session.
        if key_handle.value:
            try:
                cleanup_status = free_object(key_handle)
            except Exception as exc:
                cleanup_error = exc

            if cleanup_status != ERROR_SUCCESS or cleanup_error:
                raise ProviderUnavailableError(
                    "Unable to release temporary CNG key handle. "
                    f"Windows status: {_status_text(cleanup_status)}"
                ) from cleanup_error

        session.close()

    if result is None:
        raise ProviderUnavailableError(
            "RSA key qualification produced no result."
        )

    return result


if __name__ == "__main__":
    print("WINDOWS CNG RSA KEY-SIZE QUALIFICATION")
    print("======================================")

    result = probe_rsa_key_size(
        SOFTWARE_KEY_STORAGE_PROVIDER,
        2048,
    )

    for name, value in result.items():
        print(f"{name}: {value}")

    print("\nQUALIFICATION COMPLETE")
