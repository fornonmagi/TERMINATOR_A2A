
"""Windows TPM CNG ephemeral RSA signing and verification diagnostic.

Tests:
- Ephemeral RSA-2048 key creation
- SHA-256 / RSA PKCS#1 v1.5 signing
- Public-key export
- Independent public-key verification
- Modified-message rejection
- Temporary handle cleanup

No persistent keys are created.
No private keys are exported.
"""

import ctypes
import os
import struct
from ctypes import wintypes

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from .windows_cng import (
    WindowsCNGProviderSession,
    PLATFORM_CRYPTO_PROVIDER,
)
from .errors import ProviderUnavailableError


ERROR_SUCCESS = 0

RSA_ALGORITHM = "RSA"
NCRYPT_LENGTH_PROPERTY = "Length"
NCRYPT_PAD_PKCS1_FLAG = 0x00000002

RSA_PUBLIC_BLOB_MAGIC = 0x31415352

TEST_MESSAGE = b"TERMINATOR CNG signing qualification test."
MODIFIED_MESSAGE = b"TERMINATOR CNG signing qualification test!"

RSA_2048 = 2048


class BCRYPT_PKCS1_PADDING_INFO(ctypes.Structure):
    """Windows CNG PKCS#1 padding information."""

    _fields_ = [
        ("pszAlgId", wintypes.LPCWSTR),
    ]


def _status_text(status: int) -> str:
    return f"0x{status & 0xFFFFFFFF:08X}"


def probe_rsa_signing(provider_name: str) -> dict:
    """Sign and independently verify a test message."""

    if os.name != "nt":
        raise ProviderUnavailableError(
            "Windows CNG is available only on Windows."
        )

    session = WindowsCNGProviderSession(provider_name)

    key_handle = ctypes.c_void_p()
    result = None
    cleanup_status = ERROR_SUCCESS
    cleanup_error = None

    try:
        session.open()

        library = session._library
        provider_handle = session._handle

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

        sign_hash = library.NCryptSignHash
        sign_hash.restype = wintypes.DWORD
        sign_hash.argtypes = [
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_ubyte),
            wintypes.DWORD,
            ctypes.POINTER(ctypes.c_ubyte),
            wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD),
            wintypes.DWORD,
        ]

        export_key = library.NCryptExportKey
        export_key.restype = wintypes.DWORD
        export_key.argtypes = [
            ctypes.c_void_p,
            ctypes.c_void_p,
            wintypes.LPCWSTR,
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_ubyte),
            wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD),
            wintypes.DWORD,
        ]

        free_object = library.NCryptFreeObject
        free_object.restype = wintypes.DWORD
        free_object.argtypes = [ctypes.c_void_p]

        if not session.is_algorithm_supported(RSA_ALGORITHM):
            raise ProviderUnavailableError(
                f"Provider does not support RSA: {provider_name}"
            )

        # NULL key name requests an ephemeral, non-persisted key.
        status = create_key(
            provider_handle,
            ctypes.byref(key_handle),
            RSA_ALGORITHM,
            None,
            0,
            0,
        )

        if status != ERROR_SUCCESS:
            raise ProviderUnavailableError(
                "NCryptCreatePersistedKey failed. "
                f"Windows status: {_status_text(status)}"
            )

        if not key_handle.value:
            raise ProviderUnavailableError(
                "Windows returned success without a key handle."
            )

        requested_size = wintypes.DWORD(RSA_2048)

        size_buffer = ctypes.cast(
            ctypes.byref(requested_size),
            ctypes.POINTER(ctypes.c_ubyte),
        )

        status = set_property(
            key_handle,
            NCRYPT_LENGTH_PROPERTY,
            size_buffer,
            ctypes.sizeof(requested_size),
            0,
        )

        if status != ERROR_SUCCESS:
            raise ProviderUnavailableError(
                "Unable to set RSA-2048 key size. "
                f"Windows status: {_status_text(status)}"
            )

        status = finalize_key(key_handle, 0)

        if status != ERROR_SUCCESS:
            raise ProviderUnavailableError(
                "NCryptFinalizeKey failed. "
                f"Windows status: {_status_text(status)}"
            )

        # Hash the message with SHA-256.
        digest = hashes.Hash(hashes.SHA256())
        digest.update(TEST_MESSAGE)
        digest_bytes = digest.finalize()

        digest_buffer = ctypes.create_string_buffer(digest_bytes)

        # PKCS#1 padding requires the hash algorithm identifier.
        padding_info = BCRYPT_PKCS1_PADDING_INFO("SHA256")
        padding_info_pointer = ctypes.cast(
            ctypes.byref(padding_info),
            ctypes.c_void_p,
        )

        digest_pointer = ctypes.cast(
            digest_buffer,
            ctypes.POINTER(ctypes.c_ubyte),
        )

        # First call obtains the required signature buffer length.
        signature_length = wintypes.DWORD()

        status = sign_hash(
            key_handle,
            padding_info_pointer,
            digest_pointer,
            len(digest_bytes),
            None,
            0,
            ctypes.byref(signature_length),
            NCRYPT_PAD_PKCS1_FLAG,
        )

        if status != ERROR_SUCCESS:
            raise ProviderUnavailableError(
                "NCryptSignHash signature-size query failed. "
                f"Windows status: {_status_text(status)}"
            )

        if signature_length.value == 0:
            raise ProviderUnavailableError(
                "Windows returned an empty signature length."
            )

        signature_buffer = (
            ctypes.c_ubyte * signature_length.value
        )()

        # Second call creates the signature.
        status = sign_hash(
            key_handle,
            padding_info_pointer,
            digest_pointer,
            len(digest_bytes),
            signature_buffer,
            signature_length.value,
            ctypes.byref(signature_length),
            NCRYPT_PAD_PKCS1_FLAG,
        )

        if status != ERROR_SUCCESS:
            raise ProviderUnavailableError(
                "NCryptSignHash failed. "
                f"Windows status: {_status_text(status)}"
            )

        signature = bytes(
            signature_buffer[:signature_length.value]
        )

        # Export only the RSA public-key blob.
        public_blob_length = wintypes.DWORD()

        status = export_key(
            key_handle,
            None,
            "RSAPUBLICBLOB",
            None,
            None,
            0,
            ctypes.byref(public_blob_length),
            0,
        )

        if status != ERROR_SUCCESS:
            raise ProviderUnavailableError(
                "Public-key blob size query failed. "
                f"Windows status: {_status_text(status)}"
            )

        if public_blob_length.value == 0:
            raise ProviderUnavailableError(
                "Windows returned an empty public-key blob length."
            )

        public_blob_buffer = (
            ctypes.c_ubyte * public_blob_length.value
        )()

        status = export_key(
            key_handle,
            None,
            "RSAPUBLICBLOB",
            None,
            public_blob_buffer,
            public_blob_length.value,
            ctypes.byref(public_blob_length),
            0,
        )

        if status != ERROR_SUCCESS:
            raise ProviderUnavailableError(
                "Public-key export failed. "
                f"Windows status: {_status_text(status)}"
            )

        public_blob = bytes(
            public_blob_buffer[:public_blob_length.value]
        )

        # Parse BCRYPT_RSAKEY_BLOB.
        if len(public_blob) < 24:
            raise ProviderUnavailableError(
                "RSA public-key blob is too short."
            )

        (
            magic,
            bit_length,
            exponent_length,
            modulus_length,
            prime1_length,
            prime2_length,
        ) = struct.unpack("<6I", public_blob[:24])

        if magic != RSA_PUBLIC_BLOB_MAGIC:
            raise ProviderUnavailableError(
                "Unexpected RSA public-key blob magic."
            )

        if bit_length != RSA_2048:
            raise ProviderUnavailableError(
                f"Unexpected public-key size: {bit_length}"
            )

        if prime1_length != 0 or prime2_length != 0:
            raise ProviderUnavailableError(
                "Unexpected private-key fields in public-key blob."
            )

        expected_length = (
            24 + exponent_length + modulus_length
        )

        if len(public_blob) != expected_length:
            raise ProviderUnavailableError(
                "RSA public-key blob length does not match its header."
            )

        exponent_start = 24
        modulus_start = exponent_start + exponent_length

        # Windows stores exponent and modulus as big-endian integers.
        public_exponent = int.from_bytes(
            public_blob[exponent_start:modulus_start],
            byteorder="big",
        )

        modulus = int.from_bytes(
            public_blob[modulus_start:],
            byteorder="big",
        )

        public_key = rsa.RSAPublicNumbers(
            public_exponent,
            modulus,
        ).public_key()

        # Independently verify using the exported public key.
        public_key.verify(
            signature,
            TEST_MESSAGE,
            padding.PKCS1v15(),
            hashes.SHA256(),
        )

        original_verified = True

        # Confirm a modified message cannot validate.
        modified_rejected = False

        try:
            public_key.verify(
                signature,
                MODIFIED_MESSAGE,
                padding.PKCS1v15(),
                hashes.SHA256(),
            )
        except InvalidSignature:
            modified_rejected = True

        result = {
            "provider": provider_name,
            "algorithm": "RSA-2048",
            "hash": "SHA-256",
            "padding": "PKCS#1 v1.5",
            "signature_created": True,
            "public_key_exported": True,
            "private_key_exported": False,
            "original_message_verified": original_verified,
            "modified_message_rejected": modified_rejected,
            "ephemeral_key": True,
        }

    finally:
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
            "Signing qualification produced no result."
        )

    return result


if __name__ == "__main__":
    print("WINDOWS TPM CNG RSA SIGNING QUALIFICATION")
    print("=========================================")

    result = probe_rsa_signing(
        PLATFORM_CRYPTO_PROVIDER
    )

    for name, value in result.items():
        print(f"{name}: {value}")

    print("\nTPM SIGNING QUALIFICATION COMPLETE")
