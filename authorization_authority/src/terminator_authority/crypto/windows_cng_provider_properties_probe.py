
"""Read-only Windows CNG provider implementation inspection.

Reads the provider's NCRYPT_IMPL_TYPE_PROPERTY.

Does not create, modify, export, or delete keys.
"""

import ctypes
import os
from ctypes import wintypes

from .windows_cng import (
    WindowsCNGProviderSession,
    SOFTWARE_KEY_STORAGE_PROVIDER,
    PLATFORM_CRYPTO_PROVIDER,
)
from .errors import (
    ProviderUnavailableError,
    CapabilityCheckFailedError,
)


ERROR_SUCCESS = 0

NCRYPT_IMPL_TYPE_PROPERTY = "Impl Type"

NCRYPT_IMPL_HARDWARE_FLAG = 0x00000001
NCRYPT_IMPL_SOFTWARE_FLAG = 0x00000002
NCRYPT_IMPL_REMOVABLE_FLAG = 0x00000008
NCRYPT_IMPL_HARDWARE_RNG_FLAG = 0x00000010
NCRYPT_IMPL_VIRTUAL_ISOLATION_FLAG = 0x00000020


def _status_text(status: int) -> str:
    return f"0x{status & 0xFFFFFFFF:08X}"


def inspect_provider_implementation(provider_name: str) -> dict:
    """Read the implementation type of a Windows CNG provider."""

    if os.name != "nt":
        raise ProviderUnavailableError(
            "Windows CNG is available only on Windows."
        )

    session = WindowsCNGProviderSession(provider_name)

    try:
        session.open()

        get_property = session._library.NCryptGetProperty

        get_property.restype = wintypes.DWORD
        get_property.argtypes = [
            ctypes.c_void_p,
            wintypes.LPCWSTR,
            ctypes.POINTER(ctypes.c_ubyte),
            wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD),
            wintypes.DWORD,
        ]

        implementation_type = wintypes.DWORD()
        returned_length = wintypes.DWORD()

        output_buffer = ctypes.cast(
            ctypes.byref(implementation_type),
            ctypes.POINTER(ctypes.c_ubyte),
        )

        status = get_property(
            session._handle,
            NCRYPT_IMPL_TYPE_PROPERTY,
            output_buffer,
            ctypes.sizeof(implementation_type),
            ctypes.byref(returned_length),
            0,
        )

        if status != ERROR_SUCCESS:
            raise CapabilityCheckFailedError(
                "Unable to read provider implementation type for "
                f"'{provider_name}'. "
                f"Windows status: {_status_text(status)}"
            )

        if returned_length.value != ctypes.sizeof(implementation_type):
            raise CapabilityCheckFailedError(
                "Provider returned an unexpected implementation "
                "property length."
            )

        flags = implementation_type.value

        hardware = bool(flags & NCRYPT_IMPL_HARDWARE_FLAG)
        software = bool(flags & NCRYPT_IMPL_SOFTWARE_FLAG)

        if hardware and software:
            classification = "HARDWARE_AND_SOFTWARE_FLAGS"
        elif hardware:
            classification = "HARDWARE"
        elif software:
            classification = "SOFTWARE"
        else:
            classification = "UNKNOWN"

        return {
            "provider": provider_name,
            "property": NCRYPT_IMPL_TYPE_PROPERTY,
            "raw_flags": f"0x{flags:08X}",
            "hardware_flag": hardware,
            "software_flag": software,
            "removable_flag": bool(
                flags & NCRYPT_IMPL_REMOVABLE_FLAG
            ),
            "hardware_rng_flag": bool(
                flags & NCRYPT_IMPL_HARDWARE_RNG_FLAG
            ),
            "virtual_isolation_flag": bool(
                flags & NCRYPT_IMPL_VIRTUAL_ISOLATION_FLAG
            ),
            "classification": classification,
        }

    finally:
        session.close()


def main():
    if os.name != "nt":
        raise ProviderUnavailableError(
            "This diagnostic requires Windows."
        )

    providers = (
        SOFTWARE_KEY_STORAGE_PROVIDER,
        PLATFORM_CRYPTO_PROVIDER,
    )

    print("WINDOWS CNG PROVIDER IMPLEMENTATION INSPECTION")
    print("===============================================")
    print("Read-only inspection. No keys will be changed.")
    print()

    for provider_name in providers:
        print(f"PROVIDER: {provider_name}")

        try:
            result = inspect_provider_implementation(
                provider_name
            )

            for name, value in result.items():
                print(f"{name}: {value}")

        except Exception as exc:
            print(f"INSPECTION ERROR: {type(exc).__name__}: {exc}")

        print()


if __name__ == "__main__":
    main()
