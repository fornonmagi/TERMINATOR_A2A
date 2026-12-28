"""
Temporary TPM export-control comparison diagnostic.

Creates one uniquely named RSA-2048 persisted TPM key with
NCRYPT_ALLOW_EXPORT_FLAG enabled.

It does NOT retrieve private-key material.

It compares:
- Provider's response to a private-key BLOB size query.
- Public-key export behavior.
- Reported export policy.
- Exact-key deletion and absence verification.

This is a diagnostic only, not a production key.
"""

from __future__ import annotations

import ctypes
import struct
import sys
import uuid
from datetime import datetime, timezone
from ctypes import wintypes


if sys.platform != "win32":
    raise RuntimeError("This diagnostic must run on Windows.")


# ---------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------

PROVIDER_NAME = "Microsoft Platform Crypto Provider"
ALGORITHM_NAME = "RSA"

KEY_SIZE_BITS = 2048

PROPERTY_LENGTH = "Length"
PROPERTY_EXPORT_POLICY = "Export Policy"

PUBLIC_BLOB_NAME = "RSAPUBLICBLOB"
PRIVATE_BLOB_NAME = "RSAFULLPRIVATEBLOB"

ERROR_SUCCESS = 0x00000000
NTE_PERM = 0x80090010
NTE_NOT_FOUND = 0x80090011
NTE_BAD_KEYSET = 0x80090016
NTE_EXISTS = 0x8009000F

RSA1_MAGIC = 0x31415352

# NCRYPT_ALLOW_EXPORT_FLAG
# Allows encrypted/private-key export according to provider policy.
# This diagnostic will NOT retrieve any private bytes.
ALLOW_EXPORT_POLICY = 0x00000001

KEY_NAME = (
    "TERMINATOR_DIAG_EXPORT_ALLOWED_"
    + datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    + "_"
    + uuid.uuid4().hex[:8]
)


# ---------------------------------------------------------------------
# CNG API
# ---------------------------------------------------------------------

ncrypt = ctypes.WinDLL("ncrypt.dll")

HANDLE = ctypes.c_void_p
DWORD = wintypes.DWORD
LONG = ctypes.c_long
BYTE_PTR = ctypes.POINTER(ctypes.c_ubyte)


def configure_function(name, argtypes):
    function = getattr(ncrypt, name)
    function.argtypes = argtypes
    function.restype = LONG
    return function


NCryptOpenStorageProvider = configure_function(
    "NCryptOpenStorageProvider",
    [
        ctypes.POINTER(HANDLE),
        wintypes.LPCWSTR,
        DWORD,
    ],
)

NCryptCreatePersistedKey = configure_function(
    "NCryptCreatePersistedKey",
    [
        HANDLE,
        ctypes.POINTER(HANDLE),
        wintypes.LPCWSTR,
        wintypes.LPCWSTR,
        DWORD,
        DWORD,
    ],
)

NCryptSetProperty = configure_function(
    "NCryptSetProperty",
    [
        HANDLE,
        wintypes.LPCWSTR,
        BYTE_PTR,
        DWORD,
        DWORD,
    ],
)

NCryptGetProperty = configure_function(
    "NCryptGetProperty",
    [
        HANDLE,
        wintypes.LPCWSTR,
        BYTE_PTR,
        DWORD,
        ctypes.POINTER(DWORD),
        DWORD,
    ],
)

NCryptFinalizeKey = configure_function(
    "NCryptFinalizeKey",
    [
        HANDLE,
        DWORD,
    ],
)

NCryptExportKey = configure_function(
    "NCryptExportKey",
    [
        HANDLE,
        HANDLE,
        wintypes.LPCWSTR,
        HANDLE,
        BYTE_PTR,
        DWORD,
        ctypes.POINTER(DWORD),
        DWORD,
    ],
)

NCryptDeleteKey = configure_function(
    "NCryptDeleteKey",
    [
        HANDLE,
        DWORD,
    ],
)

NCryptOpenKey = configure_function(
    "NCryptOpenKey",
    [
        HANDLE,
        ctypes.POINTER(HANDLE),
        wintypes.LPCWSTR,
        DWORD,
        DWORD,
    ],
)

NCryptFreeObject = configure_function(
    "NCryptFreeObject",
    [
        HANDLE,
    ],
)


# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------

def status_hex(status: int) -> str:
    return f"0x{status & 0xFFFFFFFF:08X}"


def check_status(operation: str, status: int) -> None:
    if status != ERROR_SUCCESS:
        raise RuntimeError(
            f"{operation} failed with status {status_hex(status)}"
        )


def set_dword_property(
    handle: HANDLE,
    property_name: str,
    value: int,
) -> None:
    value_buffer = DWORD(value)

    status = NCryptSetProperty(
        handle,
        property_name,
        ctypes.cast(
            ctypes.byref(value_buffer),
            BYTE_PTR,
        ),
        ctypes.sizeof(value_buffer),
        0,
    )

    check_status(
        f"NCryptSetProperty({property_name})",
        status,
    )


def get_dword_property(
    handle: HANDLE,
    property_name: str,
) -> int:
    buffer = ctypes.create_string_buffer(ctypes.sizeof(DWORD))
    result_size = DWORD(0)

    status = NCryptGetProperty(
        handle,
        property_name,
        ctypes.cast(buffer, BYTE_PTR),
        ctypes.sizeof(buffer),
        ctypes.byref(result_size),
        0,
    )

    check_status(
        f"NCryptGetProperty({property_name})",
        status,
    )

    if result_size.value != ctypes.sizeof(DWORD):
        raise RuntimeError(
            f"Unexpected {property_name} result size: "
            f"{result_size.value}"
        )

    return struct.unpack("<I", buffer.raw[:4])[0]


def export_public_key(handle: HANDLE) -> bytes:
    required_size = DWORD(0)

    status = NCryptExportKey(
        handle,
        None,
        PUBLIC_BLOB_NAME,
        None,
        None,
        0,
        ctypes.byref(required_size),
        0,
    )

    check_status("Public BLOB size query", status)

    if required_size.value <= 0:
        raise RuntimeError("Invalid public BLOB size.")

    buffer = ctypes.create_string_buffer(required_size.value)
    actual_size = DWORD(0)

    status = NCryptExportKey(
        handle,
        None,
        PUBLIC_BLOB_NAME,
        None,
        ctypes.cast(buffer, BYTE_PTR),
        required_size.value,
        ctypes.byref(actual_size),
        0,
    )

    check_status("Public BLOB export", status)

    if actual_size.value <= 0:
        raise RuntimeError("Public BLOB export returned no data.")

    return buffer.raw[:actual_size.value]


def inspect_public_blob(blob: bytes) -> tuple[int, int]:
    if len(blob) < 24:
        raise RuntimeError("Public RSA BLOB is too short.")

    (
        magic,
        bit_length,
        exponent_size,
        modulus_size,
        _,
        _,
    ) = struct.unpack_from("<6I", blob, 0)

    if magic != RSA1_MAGIC:
        raise RuntimeError(
            f"Unexpected RSA public BLOB magic: {magic:#x}"
        )

    expected_size = 24 + exponent_size + modulus_size

    if len(blob) != expected_size:
        raise RuntimeError(
            "Public RSA BLOB length does not match its header."
        )

    return bit_length, modulus_size


def query_private_export(handle: HANDLE) -> tuple[int, int]:
    """
    Query the required size for a private BLOB.

    No output buffer is supplied.
    No private-key bytes are retrieved.
    """

    required_size = DWORD(0)

    status = NCryptExportKey(
        handle,
        None,
        PRIVATE_BLOB_NAME,
        None,
        None,
        0,
        ctypes.byref(required_size),
        0,
    )

    return status, required_size.value


def verify_key_absent(provider_handle: HANDLE) -> tuple[bool, int]:
    """
    Verify that the exact diagnostic key cannot be reopened.

    NTE_NOT_FOUND and NTE_BAD_KEYSET both indicate that the
    named key is absent.
    """

    verification_handle = HANDLE()

    status = NCryptOpenKey(
        provider_handle,
        ctypes.byref(verification_handle),
        KEY_NAME,
        0,
        0,
    )

    if status == ERROR_SUCCESS:
        NCryptFreeObject(verification_handle)
        return False, status

    if status in (NTE_NOT_FOUND, NTE_BAD_KEYSET):
        return True, status

    return False, status


# ---------------------------------------------------------------------
# Main diagnostic
# ---------------------------------------------------------------------

def main() -> int:
    provider_handle = HANDLE()
    key_handle = HANDLE()

    key_created = False
    key_deleted = False
    key_absent = False

    diagnostic_error = None

    public_export_passed = False
    private_query_status = None
    private_query_size = None

    print("=" * 72)
    print("WINDOWS TPM EXPORT-CONTROL COMPARISON")
    print("=" * 72)

    print(f"Provider:       {PROVIDER_NAME}")
    print(f"Algorithm:      {ALGORITHM_NAME}")
    print(f"Requested size: {KEY_SIZE_BITS}")
    print(
        "Export policy:  "
        f"0x{ALLOW_EXPORT_POLICY:08X} (ALLOW_EXPORT)"
    )
    print(f"Diagnostic key: {KEY_NAME}")
    print()
    print("No existing key will be overwritten.")
    print("No private-key output buffer will be supplied.")
    print()

    try:
        # Open provider.
        status = NCryptOpenStorageProvider(
            ctypes.byref(provider_handle),
            PROVIDER_NAME,
            0,
        )

        check_status("NCryptOpenStorageProvider", status)
        print("PASS: TPM provider opened.")

        # Create unique persisted key.
        status = NCryptCreatePersistedKey(
            provider_handle,
            ctypes.byref(key_handle),
            ALGORITHM_NAME,
            KEY_NAME,
            0,
            0,
        )

        if status == NTE_EXISTS:
            raise RuntimeError(
                "Unique key name already exists. "
                "No existing key was overwritten."
            )

        check_status("NCryptCreatePersistedKey", status)

        key_created = True
        print("PASS: Temporary comparison key created.")

        # Configure RSA-2048 and export permission.
        set_dword_property(
            key_handle,
            PROPERTY_LENGTH,
            KEY_SIZE_BITS,
        )

        set_dword_property(
            key_handle,
            PROPERTY_EXPORT_POLICY,
            ALLOW_EXPORT_POLICY,
        )

        print("PASS: Export permission configured.")

        # Verify before finalization.
        configured_size = get_dword_property(
            key_handle,
            PROPERTY_LENGTH,
        )

        configured_policy = get_dword_property(
            key_handle,
            PROPERTY_EXPORT_POLICY,
        )

        print(f"Configured size: {configured_size}")
        print(
            f"Configured export policy: "
            f"0x{configured_policy:08X}"
        )

        if configured_size != KEY_SIZE_BITS:
            raise RuntimeError(
                "Configured key size does not match RSA-2048."
            )

        if configured_policy != ALLOW_EXPORT_POLICY:
            raise RuntimeError(
                "Provider did not report the requested "
                "allow-export policy."
            )

        print("PASS: Pre-finalization settings verified.")

        # Finalize.
        status = NCryptFinalizeKey(key_handle, 0)
        check_status("NCryptFinalizeKey", status)

        print("PASS: Key finalized.")

        # Verify after finalization.
        actual_size = get_dword_property(
            key_handle,
            PROPERTY_LENGTH,
        )

        actual_policy = get_dword_property(
            key_handle,
            PROPERTY_EXPORT_POLICY,
        )

        print(f"Final key size: {actual_size}")
        print(
            f"Final export policy: 0x{actual_policy:08X}"
        )

        if actual_size != KEY_SIZE_BITS:
            raise RuntimeError(
                "Final key size does not match RSA-2048."
            )

        if actual_policy != ALLOW_EXPORT_POLICY:
            raise RuntimeError(
                "Final export policy does not match "
                "the requested allow-export policy."
            )

        print("PASS: Final key properties verified.")

        # Public-key export.
        public_blob = export_public_key(key_handle)
        public_bits, modulus_size = inspect_public_blob(
            public_blob
        )

        if public_bits != KEY_SIZE_BITS:
            raise RuntimeError(
                "Public BLOB is not RSA-2048."
            )

        public_export_passed = True

        print(
            f"PASS: Public-key export succeeded "
            f"({public_bits} bits, {modulus_size}-byte modulus)."
        )

        # Private-key BLOB size query only.
        print()
        print("PRIVATE-KEY EXPORT SIZE QUERY")
        print("No output buffer will be supplied.")

        private_query_status, private_query_size = (
            query_private_export(key_handle)
        )

        print(
            "Windows status: "
            f"{status_hex(private_query_status)}"
        )
        print(
            f"Reported required size: {private_query_size}"
        )

        if private_query_status == ERROR_SUCCESS:
            print(
                "RESULT: Provider accepted the private BLOB "
                "size query. No private bytes were retrieved."
            )

        elif private_query_status == NTE_PERM:
            print(
                "RESULT: Provider denied the query with "
                "NTE_PERM despite the allow-export policy."
            )

        else:
            print(
                "RESULT: Provider rejected the requested BLOB "
                "query. This may indicate unsupported BLOB "
                "type or another provider restriction."
            )

    except Exception as exc:
        diagnostic_error = str(exc)
        print()
        print(f"DIAGNOSTIC ERROR: {diagnostic_error}")

    finally:
        print()
        print("-" * 72)
        print("CLEANUP")
        print("-" * 72)

        if key_created and key_handle:
            status = NCryptDeleteKey(key_handle, 0)

            if status == ERROR_SUCCESS:
                key_handle = HANDLE()
                key_deleted = True
                print("PASS: Temporary comparison key deleted.")

            else:
                print(
                    "WARNING: Key deletion failed: "
                    f"{status_hex(status)}"
                )

                free_status = NCryptFreeObject(key_handle)
                key_handle = HANDLE()

                if free_status == ERROR_SUCCESS:
                    print(
                        "Key handle released. Persisted key may "
                        "still exist and requires investigation."
                    )
                else:
                    print(
                        "WARNING: Key handle release failed: "
                        f"{status_hex(free_status)}"
                    )

        elif key_handle:
            free_status = NCryptFreeObject(key_handle)
            key_handle = HANDLE()

            if free_status != ERROR_SUCCESS:
                print(
                    "WARNING: Key handle release failed: "
                    f"{status_hex(free_status)}"
                )

        if key_deleted and provider_handle:
            key_absent, absence_status = verify_key_absent(
                provider_handle
            )

            if key_absent:
                print(
                    "PASS: Key absence verified. "
                    f"Open status: {status_hex(absence_status)}"
                )
            else:
                print(
                    "WARNING: Key absence not verified. "
                    f"Open status: {status_hex(absence_status)}"
                )

        if provider_handle:
            close_status = NCryptFreeObject(provider_handle)
            provider_handle = HANDLE()

            if close_status == ERROR_SUCCESS:
                print("PASS: Provider handle released.")
            else:
                print(
                    "WARNING: Provider handle release failed: "
                    f"{status_hex(close_status)}"
                )

    # Final report.
    print()
    print("=" * 72)
    print("FINAL COMPARISON REPORT")
    print("=" * 72)

    print(f"Key created:              {key_created}")
    print(f"Policy configured:        {ALLOW_EXPORT_POLICY:#010x}")
    print(f"Public export succeeded:  {public_export_passed}")

    if private_query_status is not None:
        print(
            "Private query status:    "
            f"{status_hex(private_query_status)}"
        )
        print(
            f"Private query size:      {private_query_size}"
        )

    print(f"Key deletion succeeded:  {key_deleted}")
    print(f"Key absence verified:    {key_absent}")

    if diagnostic_error:
        print(f"Diagnostic error:         {diagnostic_error}")

    cleanup_passed = key_deleted and key_absent

    if (
        diagnostic_error is None
        and key_created
        and public_export_passed
        and cleanup_passed
        and private_query_status == ERROR_SUCCESS
    ):
        print()
        print(
            "COMPARISON CONTROL PASSED: "
            "ALLOW-EXPORT KEY QUERY SUCCEEDED."
        )
        return 0

    print()
    print(
        "COMPARISON CONTROL NOT FULLY PASSED. "
        "Review the individual results."
    )

    return 1


if __name__ == "__main__":
    raise SystemExit(main())