
"""Read-only discovery of registered Windows CNG providers."""

import ctypes
from ctypes import wintypes
import sys


class NCryptProviderName(ctypes.Structure):
    _fields_ = [
        ("pszName", wintypes.LPWSTR),
        ("pszComment", wintypes.LPWSTR),
    ]


def discover_providers():
    ncrypt = ctypes.WinDLL("ncrypt.dll")

    enum_providers = ncrypt.NCryptEnumStorageProviders
    enum_providers.restype = wintypes.DWORD
    enum_providers.argtypes = [
        ctypes.POINTER(wintypes.DWORD),
        ctypes.POINTER(ctypes.POINTER(NCryptProviderName)),
        wintypes.DWORD,
    ]

    free_buffer = ncrypt.NCryptFreeBuffer
    free_buffer.restype = wintypes.DWORD
    free_buffer.argtypes = [ctypes.c_void_p]

    provider_count = wintypes.DWORD(0)
    provider_list = ctypes.POINTER(NCryptProviderName)()

    status = enum_providers(
        ctypes.byref(provider_count),
        ctypes.byref(provider_list),
        0,
    )

    if status != 0:
        print(f"CNG ENUMERATION FAILED: 0x{status:08X}")
        return 1

    try:
        print("WINDOWS CNG PROVIDER DISCOVERY")
        print("=" * 45)
        print(f"Providers discovered: {provider_count.value}")
        print()

        for index in range(provider_count.value):
            provider = provider_list[index]

            print(f"Provider {index + 1}")
            print(f"  Name: {provider.pszName or '(unknown)'}")
            print(f"  Description: {provider.pszComment or '(none)'}")
            print()

        print("DISCOVERY COMPLETE")
        print("No keys were created, modified, or deleted.")
        return 0

    finally:
        if provider_list:
            free_buffer(ctypes.cast(provider_list, ctypes.c_void_p))


if __name__ == "__main__":
    sys.exit(discover_providers())
