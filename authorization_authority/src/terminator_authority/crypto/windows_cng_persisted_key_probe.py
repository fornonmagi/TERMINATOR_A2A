"""
Temporary TPM persisted-key export-policy diagnostic.

Purpose:
- Create one uniquely named RSA-2048 key using Microsoft Platform Crypto Provider.
- Set NCRYPT_EXPORT_POLICY_PROPERTY to zero before finalization.
- Read back the export policy and key size.
- Verify public-key export.
- Query whether private-key export is denied, without retrieving private material.
- Delete the exact key created by this diagnostic.
- Verify that the key no longer exists.

This is a diagnostic only. It does not create a production key.
"""

from __future__ import annotations

import ctypes
import struct
import sys
import uuid
from datetime import datetime, timezone
from ctypes import wintypes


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

# CNG status codes
ERROR_SUCCESS = 0x00000000
NTE_PERM = 0x80090010
NTE_NOT_FOUND = 0x80090011
NTE_EXISTS = 0x8009000F

RSA1_MAGIC = 0x31415352  # "RSA1"

# Every run gets a new name. No overwrite flag is ever used.
KEY_NAME = (
    "TERMINATOR_DIAG_NONEXPORT_"
    + datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    + "_"
    + uuid.uuid4().hex[:8]
)


# ---------------------------------------------------------------------
# Windows API setup
# ---------------------------------------------------------------------

if sys.platform != "win32":
    raise RuntimeError("This diagnostic must run on Windows.")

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
            f"{operation} failed with Windows status "
            f"{status_hex(status)}"
        )


def set_dword_property(
    key_handle: HANDLE,
    property_name: str,
    value: int,
) -> None:
    dword_value = DWORD(value)

    status = NCryptSetProperty(
        key_handle,
        property_name,
        ctypes.cast(
            ctypes.byref(dword_value),
            BYTE_PTR,
        ),
        ctypes.sizeof(dword_value),
        0,
    )

    check_status(
        f"NCryptSetProperty({property_name})",
        status,
    )


def get_dword_property(
    key_handle: HANDLE,
    property_name: str,
) -> int:
    buffer = ctypes.create_string_buffer(ctypes.sizeof(DWORD))
    result_size = DWORD(0)

    status = NCryptGetProperty(
        key_handle,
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
            f"{property_name} returned an unexpected size: "
            f"{result_size.value}"
        )

    return struct.unpack("<I", buffer.raw[:4])[0]


def export_public_key(key_handle: HANDLE) -> bytes:
    required_size = DWORD(0)

    status = NCryptExportKey(
        key_handle,
        None,
        PUBLIC_BLOB_NAME,
        None,
        None,
        0,
        ctypes.byref(required_size),
        0,
    )

    check_status(
        "Public-key export size query",
        status,
    )

    if required_size.value <= 0:
        raise RuntimeError(
            "Public-key export returned an invalid size."
        )

    output_buffer = ctypes.create_string_buffer(
        required_size.value
    )

    actual_size = DWORD(0)

    status = NCryptExportKey(
        key_handle,
        None,
        PUBLIC_BLOB_NAME,
        None,
        ctypes.cast(output_buffer, BYTE_PTR),
        required_size.value,
        ctypes.byref(actual_size),
        0,
    )

    check_status(
        "Public-key export",
        status,
    )

    if actual_size.value <= 0:
        raise RuntimeError(
            "Public-key export returned no data."
        )

    return output_buffer.raw[:actual_size.value]


def inspect_public_rsa_blob(blob: bytes) -> tuple[int, int]:
    # BCRYPT_RSAKEY_BLOB:
    # Magic, BitLength, cbPublicExp, cbModulus, cbPrime1, cbPrime2
    if len(blob) < 24:
        raise RuntimeError("Public RSA blob is too short.")

    magic, bit_length, exponent_size, modulus_size, _, _ = (
        struct.unpack_from("<6I", blob, 0)
    )

    if magic != RSA1_MAGIC:
        raise RuntimeError(
            f"Unexpected RSA public blob magic: {magic:#x}"
        )

    expected_length = 24 + exponent_size + modulus_size

    if len(blob) != expected_length:
        raise RuntimeError(
            "Public RSA blob length does not match its header."
        )

    return bit_length, modulus_size


def query_private_export(
    key_handle: HANDLE,
) -> tuple[str, int]:
    """
    Query the private export operation's required buffer size.

    No output buffer is supplied. Therefore, this diagnostic does
    not retrieve private-key material.
    """

    required_size = DWORD(0)

    status = NCryptExportKey(
        key_handle,
        None,
        PRIVATE_BLOB_NAME,
        None,
        None,
        0,
        ctypes.byref(required_size),
        0,
    )

    if status == ERROR_SUCCESS:
        return (
            "QUERY_SUCCEEDED_PRIVATE_EXPORT_NOT_BLOCKED_BY_QUERY",
            status,
        )

    if status == NTE_PERM:
        return (
            "DENIED_WITH_NTE_PERM",
            status,
        )

    return (
        "BLOCKED_OR_UNSUPPORTED_BUT_NOT_CONCLUSIVELY_POLICY_DENIED",
        status,
    )


# ---------------------------------------------------------------------
# Diagnostic
# ---------------------------------------------------------------------

def main() -> int:
    provider_handle = HANDLE()
    key_handle = HANDLE()

    key_created = False
    key_deleted = False
    deletion_verified = False

    test_error = None
    private_export_result = "NOT_TESTED"
    private_export_status = None

    print("=" * 72)
    print("WINDOWS TPM PERSISTED-KEY EXPORT-POLICY DIAGNOSTIC")
    print("=" * 72)
    print(f"Provider:       {PROVIDER_NAME}")
    print(f"Algorithm:      {ALGORITHM_NAME}")
    print(f"Requested size: {KEY_SIZE_BITS}")
    print("Export policy:  0 (no export permissions)")
    print(f"Diagnostic key: {KEY_NAME}")
    print()
    print("No existing key will be overwritten.")
    print("No private-key output buffer will be supplied.")
    print()

    try:
        # 1. Open the TPM-backed provider.
        status = NCryptOpenStorageProvider(
            ctypes.byref(provider_handle),
            PROVIDER_NAME,
            0,
        )

        check_status(
            "NCryptOpenStorageProvider",
            status,
        )

        print("PASS: TPM provider opened.")

        # 2. Create a uniquely named persisted RSA key.
        #    Flags are zero: no machine-key or overwrite flag.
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
                "The unique diagnostic key name already exists. "
                "No existing key was overwritten."
            )

        check_status(
            "NCryptCreatePersistedKey",
            status,
        )

        key_created = True
        print("PASS: Temporary named key created.")

        # 3. Set the requested RSA key size before finalization.
        set_dword_property(
            key_handle,
            PROPERTY_LENGTH,
            KEY_SIZE_BITS,
        )

        # 4. Explicitly set export policy to zero.
        set_dword_property(
            key_handle,
            PROPERTY_EXPORT_POLICY,
            0,
        )

        print("PASS: Export policy set to zero.")

        # 5. Read back both properties before finalization.
        configured_size = get_dword_property(
            key_handle,
            PROPERTY_LENGTH,
        )

        configured_export_policy = get_dword_property(
            key_handle,
            PROPERTY_EXPORT_POLICY,
        )

        print(f"Configured key size: {configured_size}")
        print(
            f"Configured export policy: "
            f"0x{configured_export_policy:08X}"
        )

        if configured_size != KEY_SIZE_BITS:
            raise RuntimeError(
                "Configured key size does not match the request."
            )

        if configured_export_policy != 0:
            raise RuntimeError(
                "Provider did not report export policy zero."
            )

        print("PASS: Pre-finalization properties verified.")

        # 6. Finalize the key.
        status = NCryptFinalizeKey(
            key_handle,
            0,
        )

        check_status(
            "NCryptFinalizeKey",
            status,
        )

        print("PASS: Key finalized.")

        # 7. Read the properties again after finalization.
        actual_size = get_dword_property(
            key_handle,
            PROPERTY_LENGTH,
        )

        actual_export_policy = get_dword_property(
            key_handle,
            PROPERTY_EXPORT_POLICY,
        )

        print(f"Final key size: {actual_size}")
        print(
            f"Final export policy: "
            f"0x{actual_export_policy:08X}"
        )

        if actual_size != KEY_SIZE_BITS:
            raise RuntimeError(
                "Final key size does not match RSA-2048."
            )

        if actual_export_policy != 0:
            raise RuntimeError(
                "Final export policy is not zero."
            )

        print("PASS: Final key properties verified.")

        # 8. Public-key export must work.
        public_blob = export_public_key(key_handle)

        public_bits, modulus_bytes = inspect_public_rsa_blob(
            public_blob
        )

        print(f"Public blob size: {len(public_blob)} bytes")
        print(f"Public RSA size: {public_bits} bits")
        print(f"RSA modulus size: {modulus_bytes} bytes")

        if public_bits != KEY_SIZE_BITS:
            raise RuntimeError(
                "Exported public key is not RSA-2048."
            )

        print("PASS: Public-key export succeeded.")

        # 9. Attempt private export as a size-only query.
        private_export_result, private_export_status = (
            query_private_export(key_handle)
        )

        print()
        print("PRIVATE-KEY EXPORT POLICY TEST")
        print(f"Result: {private_export_result}")
        print(
            "Windows status: "
            f"{status_hex(private_export_status)}"
        )

        if private_export_status == NTE_PERM:
            print(
                "PASS: Provider denied the private export query "
                "with NTE_PERM."
            )
        elif private_export_status == ERROR_SUCCESS:
            print(
                "WARNING: Provider accepted the private export "
                "size query. No private bytes were requested."
            )
        else:
            print(
                "INCONCLUSIVE: The query failed, but the status "
                "does not conclusively establish export-policy "
                "enforcement."
            )

    except Exception as exc:
        test_error = str(exc)
        print()
        print(f"DIAGNOSTIC ERROR: {test_error}")

    finally:
        print()
        print("-" * 72)
        print("CLEANUP")
        print("-" * 72)

        # Delete only the exact key created by this execution.
        if key_created and key_handle:
            status = NCryptDeleteKey(
                key_handle,
                0,
            )

            if status == ERROR_SUCCESS:
                key_handle = HANDLE()
                key_deleted = True
                print("PASS: Diagnostic key deletion succeeded.")
            else:
                print(
                    "WARNING: Diagnostic key deletion failed: "
                    f"{status_hex(status)}"
                )

                # NCryptDeleteKey frees the handle on success.
                # On failure, release the handle without deleting
                # any other key.
                free_status = NCryptFreeObject(key_handle)
                key_handle = HANDLE()

                if free_status == ERROR_SUCCESS:
                    print(
                        "The key handle was released, but the "
                        "persisted key may still exist."
                    )
                else:
                    print(
                        "WARNING: Key handle release also failed: "
                        f"{status_hex(free_status)}"
                    )

        elif key_handle:
            # A handle exists but this execution did not confirm
            # successful creation. Release the handle only.
            free_status = NCryptFreeObject(key_handle)
            key_handle = HANDLE()

            if free_status != ERROR_SUCCESS:
                print(
                    "WARNING: Uncreated-key handle release failed: "
                    f"{status_hex(free_status)}"
                )

        # Verify that the exact diagnostic name is absent.
        if key_deleted and provider_handle:
            verification_handle = HANDLE()

            status = NCryptOpenKey(
                provider_handle,
                ctypes.byref(verification_handle),
                KEY_NAME,
                0,
                0,
            )

            if status == NTE_NOT_FOUND:
                deletion_verified = True
                print(
                    "PASS: Reopening the diagnostic key returned "
                    "NTE_NOT_FOUND. Key absence verified."
                )

            elif status == ERROR_SUCCESS:
                print(
                    "FAIL: Diagnostic key still exists after "
                    "the deletion attempt."
                )

                NCryptFreeObject(verification_handle)

            else:
                print(
                    "INCONCLUSIVE: Could not verify key absence. "
                    f"Status: {status_hex(status)}"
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

    # -----------------------------------------------------------------
    # Final report
    # -----------------------------------------------------------------

    print()
    print("=" * 72)
    print("FINAL DIAGNOSTIC REPORT")
    print("=" * 72)

    print(f"Key created:                 {key_created}")
    print(f"Private export result:       {private_export_result}")
    print(f"Key deletion succeeded:     {key_deleted}")
    print(f"Key absence verified:       {deletion_verified}")

    if test_error:
        print(f"Diagnostic error:            {test_error}")

    policy_test_passed = (
        private_export_status == NTE_PERM
    )

    overall_passed = (
        test_error is None
        and key_created
        and key_deleted
        and deletion_verified
        and policy_test_passed
    )

    if overall_passed:
        print()
        print("TPM NONEXPORTABILITY DIAGNOSTIC PASSED.")
        return 0

    print()
    print("TPM NONEXPORTABILITY DIAGNOSTIC NOT FULLY PASSED.")
    print(
        "Review the individual results. A failed or inconclusive "
        "test is not evidence of non-exportability."
    )

    return 1


if __name__ == "__main__":
    raise SystemExit(main())