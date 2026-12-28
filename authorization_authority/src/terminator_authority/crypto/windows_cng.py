
"""Low-level Windows CNG provider session management.

Supports provider opening, closing, and read-only algorithm queries.

This module does not create, modify, export, or delete cryptographic keys.
"""

import ctypes
import os
from ctypes import wintypes

from .errors import (
    ProviderUnavailableError,
    UnsupportedAlgorithmError,
)


ERROR_SUCCESS = 0

SOFTWARE_KEY_STORAGE_PROVIDER = (
    "Microsoft Software Key Storage Provider"
)

PLATFORM_CRYPTO_PROVIDER = (
    "Microsoft Platform Crypto Provider"
)

RSA_ALGORITHM = "RSA"


class WindowsCNGProviderSession:
    """Manage an explicitly selected Windows CNG provider session."""

    def __init__(self, provider_name: str):
        if not isinstance(provider_name, str) or not provider_name.strip():
            raise ValueError("Provider name must be a non-empty string.")

        self.provider_name = provider_name
        self._library = None
        self._handle = ctypes.c_void_p()
        self._opened = False

    @property
    def is_open(self) -> bool:
        return self._opened and bool(self._handle.value)

    def _require_open(self) -> None:
        if not self.is_open:
            raise ProviderUnavailableError(
                "CNG provider session is not open."
            )

    def open(self) -> None:
        """Open the selected Windows CNG storage provider."""

        if os.name != "nt":
            raise ProviderUnavailableError(
                "Windows CNG is available only on Windows."
            )

        if self.is_open:
            return

        try:
            library = ctypes.WinDLL("ncrypt.dll")
        except OSError as exc:
            raise ProviderUnavailableError(
                f"Unable to load ncrypt.dll: {exc}"
            ) from exc

        open_provider = library.NCryptOpenStorageProvider

        open_provider.restype = wintypes.DWORD
        open_provider.argtypes = [
            ctypes.POINTER(ctypes.c_void_p),
            wintypes.LPCWSTR,
            wintypes.DWORD,
        ]

        handle = ctypes.c_void_p()

        status = open_provider(
            ctypes.byref(handle),
            self.provider_name,
            0,
        )

        if status != ERROR_SUCCESS:
            raise ProviderUnavailableError(
                f"Unable to open provider '{self.provider_name}'. "
                f"Windows status: 0x{status:08X}"
            )

        if not handle.value:
            raise ProviderUnavailableError(
                "Windows returned success without a valid provider handle."
            )

        self._library = library
        self._handle = handle
        self._opened = True

    def is_algorithm_supported(self, algorithm: str) -> bool:
        """Query whether the open provider supports an algorithm.

        Uses zero flags. This is a capability query only.
        """

        self._require_open()

        if not isinstance(algorithm, str) or not algorithm.strip():
            raise ValueError("Algorithm name must be non-empty.")

        query = self._library.NCryptIsAlgSupported

        query.restype = wintypes.DWORD
        query.argtypes = [
            ctypes.c_void_p,
            wintypes.LPCWSTR,
            wintypes.DWORD,
        ]

        status = query(
            self._handle,
            algorithm,
            0,
        )

        if status == ERROR_SUCCESS:
            return True

        if status in (0x80090008, 0x80090029):
            return False

        raise UnsupportedAlgorithmError(
            f"Unable to confirm algorithm '{algorithm}' for "
            f"provider '{self.provider_name}'. "
            f"Windows status: 0x{status & 0xFFFFFFFF:08X}"
        )

    def close(self) -> None:
        """Release the native Windows CNG provider handle."""

        if not self.is_open:
            self._opened = False
            self._handle = ctypes.c_void_p()
            self._library = None
            return

        free_object = self._library.NCryptFreeObject

        free_object.restype = wintypes.DWORD
        free_object.argtypes = [ctypes.c_void_p]

        status = free_object(self._handle)

        if status != ERROR_SUCCESS:
            raise ProviderUnavailableError(
                f"Unable to close provider '{self.provider_name}'. "
                f"Windows status: 0x{status & 0xFFFFFFFF:08X}"
            )

        self._handle = ctypes.c_void_p()
        self._opened = False
        self._library = None

    def __enter__(self):
        self.open()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
        return False
