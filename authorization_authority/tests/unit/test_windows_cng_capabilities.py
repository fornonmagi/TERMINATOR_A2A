
"""Unit tests for read-only Windows CNG capability discovery."""

import ctypes
import sys

from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest

from terminator_authority.crypto.errors import (
    CapabilityCheckFailedError,
    ProviderUnavailableError,
)
from terminator_authority.crypto.models import (
    CapabilityStatus,
    ProviderType,
)
from terminator_authority.crypto.windows_cng_capabilities import (
    ERROR_SUCCESS,
    NCRYPT_IMPL_HARDWARE_FLAG,
    NCRYPT_IMPL_SOFTWARE_FLAG,
    ProviderInspection,
    WindowsCNGCapabilityDiscovery,
)


class FakeFunction:
    """Callable mock that supports ctypes function attributes."""

    def __init__(self, result):
        self.result = result
        self.argtypes = None
        self.restype = None

    def __call__(self, *args):
        return self.result


class FakeDLL:
    """Minimal fake Windows CNG DLL."""

    def __init__(self, **functions):
        for name, function in functions.items():
            setattr(self, name, function)


def make_discovery(provider_name="Test Provider"):
    return WindowsCNGCapabilityDiscovery(provider_name)


def make_inspection(
    provider_name="Test Provider",
    flags=NCRYPT_IMPL_HARDWARE_FLAG,
):
    return ProviderInspection(
        provider_name=provider_name,
        implementation_flags=flags,
        hardware=bool(flags & NCRYPT_IMPL_HARDWARE_FLAG),
        software=bool(flags & NCRYPT_IMPL_SOFTWARE_FLAG),
        removable=False,
        hardware_rng=False,
        virtual_isolation=False,
        classification=WindowsCNGCapabilityDiscovery._classify_flags(
            flags
        ),
        inspected_at_utc=datetime.now(timezone.utc),
    )


# ---------------------------------------------------------
# Provider input validation
# ---------------------------------------------------------

def test_empty_provider_name_rejected():
    with pytest.raises(ValueError):
        make_discovery("")


def test_whitespace_provider_name_rejected():
    with pytest.raises(ValueError):
        make_discovery("   ")


def test_non_string_provider_name_rejected():
    with pytest.raises(ValueError):
        make_discovery(None)


# ---------------------------------------------------------
# Provider classification
# ---------------------------------------------------------

def test_hardware_classification():
    result = make_discovery()._classify_flags(
        NCRYPT_IMPL_HARDWARE_FLAG
    )

    assert result == "HARDWARE"


def test_software_classification():
    result = make_discovery()._classify_flags(
        NCRYPT_IMPL_SOFTWARE_FLAG
    )

    assert result == "SOFTWARE"


def test_mixed_classification():
    result = make_discovery()._classify_flags(
        NCRYPT_IMPL_HARDWARE_FLAG
        | NCRYPT_IMPL_SOFTWARE_FLAG
    )

    assert result == "MIXED"


def test_unknown_classification():
    result = make_discovery()._classify_flags(0)

    assert result == "UNKNOWN"


def test_inspection_result_has_aware_timestamp():
    result = make_inspection()

    assert result.inspected_at_utc.tzinfo is not None
    assert result.inspected_at_utc.utcoffset().total_seconds() == 0


# ---------------------------------------------------------
# Algorithm input validation
# ---------------------------------------------------------

def test_algorithm_empty_string_rejected():
    with pytest.raises(ValueError):
        make_discovery().is_algorithm_supported("")


def test_algorithm_whitespace_rejected():
    with pytest.raises(ValueError):
        make_discovery().is_algorithm_supported("   ")


# ---------------------------------------------------------
# Platform and cleanup behavior
# ---------------------------------------------------------

def test_non_windows_open_fails_closed(monkeypatch):
    discovery = make_discovery()

    monkeypatch.setattr(
        "terminator_authority.crypto.windows_cng_capabilities.sys.platform",
        "linux",
    )

    with pytest.raises(ProviderUnavailableError):
        discovery.open()


def test_close_without_open_is_safe():
    discovery = make_discovery()

    discovery.close()

    assert discovery._provider_handle is None


def test_discovery_closes_after_inspection_failure():
    discovery = make_discovery()

    discovery.inspect_provider = MagicMock(
        side_effect=CapabilityCheckFailedError(
            "Simulated inspection failure"
        )
    )
    discovery.close = MagicMock()

    with pytest.raises(CapabilityCheckFailedError):
        discovery.discover()

    discovery.close.assert_called_once()


def test_success_status_constant():
    assert ERROR_SUCCESS == 0


# ---------------------------------------------------------
# Structured capability reporting
# ---------------------------------------------------------

def prepare_successful_discovery(monkeypatch, rsa_supported=True):
    discovery = make_discovery("Test Provider")

    inspection = make_inspection(
        provider_name="Test Provider",
        flags=NCRYPT_IMPL_HARDWARE_FLAG,
    )

    monkeypatch.setattr(
        discovery,
        "inspect_provider",
        MagicMock(return_value=inspection),
    )

    monkeypatch.setattr(
        discovery,
        "is_algorithm_supported",
        MagicMock(return_value=rsa_supported),
    )

    monkeypatch.setattr(
        discovery,
        "close",
        MagicMock(),
    )

    return discovery


def test_structured_report_returns_provider_capabilities(monkeypatch):
    discovery = prepare_successful_discovery(monkeypatch)

    result = discovery.discover_capabilities()

    from terminator_authority.crypto.models import ProviderCapabilities

    assert isinstance(result, ProviderCapabilities)
    assert result.provider_id == "Test Provider"
    assert result.provider_type is ProviderType.WINDOWS_CNG


def test_structured_report_distinguishes_rsa_from_rs256(monkeypatch):
    discovery = prepare_successful_discovery(monkeypatch)

    result = discovery.discover_capabilities()

    algorithm_statuses = {
        item.target: item.status
        for item in result.algorithms
    }

    assert (
        algorithm_statuses["RSA"]
        is CapabilityStatus.VERIFIED_SUPPORTED
    )

    assert (
        algorithm_statuses["RS256"]
        is CapabilityStatus.UNKNOWN
    )


def test_structured_report_leaves_untested_key_sizes_unknown(monkeypatch):
    discovery = prepare_successful_discovery(monkeypatch)

    result = discovery.discover_capabilities()

    key_size_statuses = {
        item.target: item.status
        for item in result.rsa_key_sizes
    }

    assert key_size_statuses["2048"] is CapabilityStatus.UNKNOWN
    assert key_size_statuses["3072"] is CapabilityStatus.UNKNOWN


def test_structured_report_leaves_protection_unverified(monkeypatch):
    discovery = prepare_successful_discovery(monkeypatch)

    result = discovery.discover_capabilities()

    assert (
        result.private_key_protection
        is CapabilityStatus.UNKNOWN
    )

    assert (
        result.non_exportable_keys
        is CapabilityStatus.UNKNOWN
    )

    assert result.persistent_keys is CapabilityStatus.UNKNOWN
    assert result.key_rotation is CapabilityStatus.UNKNOWN

    protection_statuses = {
        item.target: item.status
        for item in result.protection_levels
    }

    assert protection_statuses["tpm"] is CapabilityStatus.UNKNOWN
    assert protection_statuses["software_ksp"] is CapabilityStatus.UNKNOWN


def test_structured_report_records_point_in_time_availability(monkeypatch):
    discovery = prepare_successful_discovery(monkeypatch)

    result = discovery.discover_capabilities()

    assert (
        result.availability
        is CapabilityStatus.VERIFIED_SUPPORTED
    )

    assert result.observed_at_utc.tzinfo is not None


def test_structured_report_records_unsupported_rsa(monkeypatch):
    discovery = prepare_successful_discovery(
        monkeypatch,
        rsa_supported=False,
    )

    result = discovery.discover_capabilities()

    rsa_capability = next(
        item for item in result.algorithms
        if item.target == "RSA"
    )

    assert (
        rsa_capability.status
        is CapabilityStatus.VERIFIED_UNSUPPORTED
    )

    assert rsa_capability.evidence
    assert "unsupported" in rsa_capability.evidence.lower()


def test_structured_report_closes_provider_after_success(monkeypatch):
    discovery = prepare_successful_discovery(monkeypatch)

    discovery.discover_capabilities()

    discovery.close.assert_called_once()


def test_structured_report_closes_provider_after_failure(monkeypatch):
    discovery = make_discovery("Test Provider")

    discovery.inspect_provider = MagicMock(
        side_effect=CapabilityCheckFailedError(
            "Simulated provider inspection failure"
        )
    )

    discovery.close = MagicMock()

    with pytest.raises(CapabilityCheckFailedError):
        discovery.discover_capabilities()

    discovery.close.assert_called_once()


# ---------------------------------------------------------
# Windows API boundary tests
# ---------------------------------------------------------

def test_provider_open_failure(monkeypatch):
    discovery = make_discovery("Missing Provider")

    fake_dll = FakeDLL(
        NCryptOpenStorageProvider=FakeFunction(0x80090011)
    )

    monkeypatch.setattr(
        sys.modules["ctypes"],
        "WinDLL",
        lambda name: fake_dll,
        raising=False,
    )

    monkeypatch.setattr(
        "terminator_authority.crypto.windows_cng_capabilities.sys.platform",
        "win32",
    )

    with pytest.raises(ProviderUnavailableError):
        discovery.open()

    assert discovery._provider_handle is None


def test_provider_property_query_failure():
    discovery = make_discovery()

    discovery._provider_handle = ctypes.c_void_p(123)

    discovery._dll = FakeDLL(
        NCryptGetProperty=FakeFunction(0x80090001),
        NCryptFreeObject=FakeFunction(ERROR_SUCCESS),
    )

    discovery.close = MagicMock()

    with pytest.raises(CapabilityCheckFailedError):
        discovery.discover_capabilities()

    discovery.close.assert_called_once()


def test_unexpected_algorithm_query_error():
    discovery = make_discovery()

    discovery._provider_handle = ctypes.c_void_p(123)

    discovery._dll = FakeDLL(
        NCryptIsAlgSupported=FakeFunction(0x80090001)
    )

    with pytest.raises(CapabilityCheckFailedError):
        discovery.is_algorithm_supported("RSA")


def test_provider_handle_cleanup_failure():
    discovery = make_discovery()

    discovery._provider_handle = ctypes.c_void_p(123)

    discovery._dll = FakeDLL(
        NCryptFreeObject=FakeFunction(0x80090001)
    )

    with pytest.raises(CapabilityCheckFailedError):
        discovery.close()

    assert discovery._provider_handle is None
