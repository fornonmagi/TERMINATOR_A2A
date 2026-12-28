
"""Read-only Windows CNG RSA capability discovery."""

import ctypes
from ctypes import wintypes
import sys


ERROR_SUCCESS = 0
BCRYPT_RSA_ALGORITHM = "RSA"


def discover_capabilities():
    ncrypt = ctypes.WinDLL("ncrypt.dll")

    open_provider = ncrypt.NCryptOpenStorageProvider
    open_provider.restype = wintypes.LONG
    open_provider.argtypes = [
        ctypes.POINTER(ctypes.c_void_p),
        wintypes.LPCWSTR,
        wintypes.DWORD,
    ]

    is_algorithm_supported = ncrypt.NCryptIsAlgSupported
    is_algorithm_supported.restype = wintypes.LONG
    is_algorithm_supported.argtypes = [
        ctypes.c_void_p,
        wintypes.LPCWSTR,
        wintypes.DWORD,
    ]

    free_object = ncrypt.NCryptFreeObject
    free_object.restype = wintypes.LONG
    free_object.argtypes = [ctypes.c_void_p]

    providers = [
        "Microsoft Software Key Storage Provider",
        "Microsoft Passport Key Storage Provider",
        "Microsoft Platform Crypto Provider",
        "Microsoft Smart Card Key Storage Provider",
    ]

    print("WINDOWS CNG RSA CAPABILITY DISCOVERY")
    print("=" * 55)
    print("Query flags: 0")

    for name in providers:
        print(f"\nProvider: {name}")

        handle = ctypes.c_void_p()

        status = open_provider(
            ctypes.byref(handle),
            name,
            0,
        )

        if status != ERROR_SUCCESS:
            print(f"  OPEN FAILED: 0x{status & 0xFFFFFFFF:08X}")
            continue

        print("  OPEN: SUCCESS")

        try:
            status = is_algorithm_supported(
                handle,
                BCRYPT_RSA_ALGORITHM,
                0,
            )

            if status == ERROR_SUCCESS:
                print("  RSA: SUPPORTED")
            else:
                print(
                    "  RSA: NOT CONFIRMED "
                    f"(0x{status & 0xFFFFFFFF:08X})"
                )

        finally:
            free_object(handle)

    print("\nDISCOVERY COMPLETE")
    print("No keys were created, modified, or deleted.")
    return 0


if __name__ == "__main__":
    sys.exit(discover_capabilities())
