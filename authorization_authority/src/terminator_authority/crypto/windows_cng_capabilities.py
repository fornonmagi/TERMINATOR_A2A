
"""Read-only Windows CNG provider capability discovery.

Provider-level inspection only.

This module does not:
- Create, delete, or modify cryptographic keys.
- Modify provider configuration.
- Claim key-level TPM protection.
- Claim private-key non-exportability.
- Claim RSA key-size support without direct evidence.
- Qualify a provider for production use.
"""

from __future__ import annotations

import ctypes
import sys

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from .errors import (
    CapabilityCheckFailedError,
    ProviderUnavailableError,
)
from .models import (
    Algorithm,
    CapabilityStatus,
    CapabilitySupport,
    ProtectionLevel,
    ProviderCapabilities,
    ProviderType,
)


NCRYPT_IMPL_TYPE_PROPERTY = "Impl Type"

NCRYPT_IMPL_HARDWARE_FLAG = 0x00000001
NCRYPT_IMPL_SOFTWARE_FLAG = 0x00000002
NCRYPT_IMPL_REMOVABLE_FLAG = 0x00000008
NCRYPT_IMPL_HARDWARE_RNG_FLAG = 0x00000020
NCRYPT_IMPL_VIRTUAL_ISOLATION_FLAG = 0x00000040

ERROR_SUCCESS = 0


@dataclass(frozen=True)
class ProviderInspection:
    """Provider-level observations from Windows CNG."""

    provider_name: str
    implementation_flags: int
    hardware: bool
    software: bool
    removable: bool
    hardware_rng: bool
    virtual_isolation: bool
    classification: str
    inspected_at_utc: datetime


class WindowsCNGCapabilityDiscovery:
    """Read-only capability discovery for a Windows CNG provider."""

    def __init__(self, provider_name: str) -> None:
        if not isinstance(provider_name, str) or not provider_name.strip():
            raise ValueError("Provider name must be a nonempty string.")

        self.provider_name = provider_name
        self._dll: Any = None
        self._provider_handle: ctypes.c_void_p | None = None

    @staticmethod
    def _classify_flags(flags: int) -> str:
        """Classify provider implementation flags."""

        hardware = bool(flags & NCRYPT_IMPL_HARDWARE_FLAG)
        software = bool(flags & NCRYPT_IMPL_SOFTWARE_FLAG)

        if hardware and software:
            return "MIXED"

        if hardware:
            return "HARDWARE"

        if software:
            return "SOFTWARE"

        return "UNKNOWN"

    def open(self) -> None:
        """Open the provider without creating or modifying keys."""

        if sys.platform != "win32":
            raise ProviderUnavailableError(
                "Windows CNG is available only on Windows."
            )

        if self._provider_handle is not None:
            return

        try:
            self._dll = ctypes.WinDLL("ncrypt.dll")

            open_provider = self._dll.NCryptOpenStorageProvider
            open_provider.argtypes = [
                ctypes.POINTER(ctypes.c_void_p),
                ctypes.c_wchar_p,
                ctypes.c_uint32,
            ]
            open_provider.restype = ctypes.c_long

            handle = ctypes.c_void_p()

            status = open_provider(
                ctypes.byref(handle),
                self.provider_name,
                0,
            )

            if status != ERROR_SUCCESS:
                raise ProviderUnavailableError(
                    f"Could not open provider "
                    f"{self.provider_name!r}: "
                    f"0x{status & 0xFFFFFFFF:08X}"
                )

            self._provider_handle = handle

        except ProviderUnavailableError:
            raise
        except Exception as exc:
            raise ProviderUnavailableError(
                f"Provider inspection failed: {exc}"
            ) from exc

    def close(self) -> None:
        """Release the provider handle."""

        if self._provider_handle is None:
            return

        handle = self._provider_handle
        self._provider_handle = None

        free_object = self._dll.NCryptFreeObject
        free_object.argtypes = [ctypes.c_void_p]
        free_object.restype = ctypes.c_long

        status = free_object(handle)

        if status != ERROR_SUCCESS:
            raise CapabilityCheckFailedError(
                f"Could not close provider handle: "
                f"0x{status & 0xFFFFFFFF:08X}"
            )

    def __enter__(self) -> WindowsCNGCapabilityDiscovery:
        self.open()
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()

    def is_algorithm_supported(self, algorithm: str) -> bool:
        """Check whether the provider recognizes an algorithm."""

        if not isinstance(algorithm, str) or not algorithm.strip():
            raise ValueError("Algorithm must be a nonempty string.")

        self.open()

        check_algorithm = self._dll.NCryptIsAlgSupported
        check_algorithm.argtypes = [
            ctypes.c_void_p,
            ctypes.c_wchar_p,
            ctypes.c_uint32,
        ]
        check_algorithm.restype = ctypes.c_long

        status = check_algorithm(
            self._provider_handle,
            algorithm,
            0,
        )

        if status == ERROR_SUCCESS:
            return True

        unsigned_status = status & 0xFFFFFFFF

        if unsigned_status in (0x80090008, 0x80090029):
            return False

        raise CapabilityCheckFailedError(
            f"Algorithm capability check failed for {algorithm!r}: "
            f"0x{unsigned_status:08X}"
        )

    def inspect_provider(self) -> ProviderInspection:
        """Read provider implementation flags."""

        self.open()

        get_property = self._dll.NCryptGetProperty
        get_property.argtypes = [
            ctypes.c_void_p,
            ctypes.c_wchar_p,
            ctypes.c_void_p,
            ctypes.c_uint32,
            ctypes.POINTER(ctypes.c_uint32),
            ctypes.c_uint32,
        ]
        get_property.restype = ctypes.c_long

        required_size = ctypes.c_uint32()

        status = get_property(
            self._provider_handle,
            NCRYPT_IMPL_TYPE_PROPERTY,
            None,
            0,
            ctypes.byref(required_size),
            0,
        )

        if status != ERROR_SUCCESS:
            raise CapabilityCheckFailedError(
                f"Could not query provider implementation type: "
                f"0x{status & 0xFFFFFFFF:08X}"
            )

        if required_size.value < ctypes.sizeof(ctypes.c_uint32):
            raise CapabilityCheckFailedError(
                "Provider returned an invalid implementation-property size."
            )

        value = ctypes.c_uint32()

        status = get_property(
            self._provider_handle,
            NCRYPT_IMPL_TYPE_PROPERTY,
            ctypes.byref(value),
            ctypes.sizeof(value),
            ctypes.byref(required_size),
            0,
        )

        if status != ERROR_SUCCESS:
            raise CapabilityCheckFailedError(
                f"Could not read provider implementation type: "
                f"0x{status & 0xFFFFFFFF:08X}"
            )

        flags = value.value

        return ProviderInspection(
            provider_name=self.provider_name,
            implementation_flags=flags,
            hardware=bool(flags & NCRYPT_IMPL_HARDWARE_FLAG),
            software=bool(flags & NCRYPT_IMPL_SOFTWARE_FLAG),
            removable=bool(flags & NCRYPT_IMPL_REMOVABLE_FLAG),
            hardware_rng=bool(flags & NCRYPT_IMPL_HARDWARE_RNG_FLAG),
            virtual_isolation=bool(
                flags & NCRYPT_IMPL_VIRTUAL_ISOLATION_FLAG
            ),
            classification=self._classify_flags(flags),
            inspected_at_utc=datetime.now(timezone.utc),
        )

    def discover(self) -> ProviderInspection:
        """Perform provider-level inspection."""

        try:
            return self.inspect_provider()
        finally:
            self.close()

    def discover_capabilities(self) -> ProviderCapabilities:
        """
        Produce a structured capability report.

        RSA recognition is reported separately from RS256.
        Untested capabilities remain UNKNOWN.

        Availability represents successful inspection at this
        particular point in time, not a future availability guarantee.
        """

        try:
            inspection = self.inspect_provider()

            rsa_supported = self.is_algorithm_supported("RSA")

            if rsa_supported:
                rsa_status = CapabilityStatus.VERIFIED_SUPPORTED
                rsa_evidence = (
                    "Windows NCryptIsAlgSupported returned success "
                    "for RSA during this inspection."
                )
            else:
                rsa_status = CapabilityStatus.VERIFIED_UNSUPPORTED
                rsa_evidence = (
                    "Windows NCryptIsAlgSupported returned a recognized "
                    "unsupported-algorithm status for RSA."
                )

            unknown = CapabilityStatus.UNKNOWN

            return ProviderCapabilities(
                provider_id=self.provider_name,
                provider_type=ProviderType.WINDOWS_CNG,

                algorithms=(
                    CapabilitySupport(
                        target="RSA",
                        status=rsa_status,
                        evidence=rsa_evidence,
                    ),
                    CapabilitySupport(
                        target=Algorithm.RS256.value,
                        status=unknown,
                        evidence=(
                            "Complete RS256 signing qualification "
                            "has not been performed."
                        ),
                    ),
                ),

                rsa_key_sizes=(
                    CapabilitySupport(
                        target="2048",
                        status=unknown,
                        evidence=(
                            "Key-size qualification is not performed "
                            "by provider-level discovery."
                        ),
                    ),
                    CapabilitySupport(
                        target="3072",
                        status=unknown,
                        evidence=(
                            "Key-size qualification is not performed "
                            "by provider-level discovery."
                        ),
                    ),
                ),

                signing_mechanisms=(
                    CapabilitySupport(
                        target="rsa_pkcs1_v1_5_sha256",
                        status=unknown,
                        evidence=(
                            "Complete signing-mechanism qualification "
                            "has not been performed."
                        ),
                    ),
                ),

                protection_levels=(
                    CapabilitySupport(
                        target=ProtectionLevel.SOFTWARE_KSP.value,
                        status=unknown,
                        evidence=(
                            "Provider classification does not establish "
                            "key-level software protection."
                        ),
                    ),
                    CapabilitySupport(
                        target=ProtectionLevel.TPM.value,
                        status=unknown,
                        evidence=(
                            "Hardware provider classification does not "
                            "prove individual key TPM protection."
                        ),
                    ),
                ),

                private_key_protection=unknown,
                non_exportable_keys=unknown,
                persistent_keys=unknown,
                key_rotation=unknown,

                availability=CapabilityStatus.VERIFIED_SUPPORTED,

                observed_at_utc=inspection.inspected_at_utc,
            )

        finally:
            self.close()
