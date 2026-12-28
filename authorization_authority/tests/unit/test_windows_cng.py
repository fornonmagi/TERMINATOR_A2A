
"""Unit tests for Windows CNG provider session management."""

import ctypes
import sys

import pytest

sys.path.insert(
    0,
    r"D:\Terminator_A2A\authorization_authority\src",
)

from terminator_authority.crypto.errors import (
    ProviderUnavailableError,
    UnsupportedAlgorithmError,
)
from terminator_authority.crypto.windows_cng import (
    WindowsCNGProviderSession,
)


class FakeCNGFunction:
    """Simulate a ctypes native function."""

    def __init__(self, callback):
        self.callback = callback
        self.restype = None
        self.argtypes = None

    def __call__(self, *args):
        return self.callback(*args)


class FakeCNGLibrary:
    def __init__(
        self,
        open_status=0,
        close_status=0,
        algorithm_status=0,
    ):
        self.open_status = open_status
        self.close_status = close_status
        self.algorithm_status = algorithm_status

        self.open_calls = 0
        self.close_calls = 0
        self.algorithm_calls = 0

        self.opened_provider = None
        self.closed_handle = None
        self.queried_algorithm = None

        self.NCryptOpenStorageProvider = FakeCNGFunction(
            self.fake_open
        )

        self.NCryptFreeObject = FakeCNGFunction(
            self.fake_close
        )

        self.NCryptIsAlgSupported = FakeCNGFunction(
            self.fake_algorithm_query
        )

    def fake_open(self, output_handle, provider_name, flags):
        self.open_calls += 1
        self.opened_provider = provider_name

        if self.open_status == 0:
            ctypes.cast(
                output_handle,
                ctypes.POINTER(ctypes.c_void_p),
            )[0] = ctypes.c_void_p(1234)

        return self.open_status

    def fake_close(self, handle):
        self.close_calls += 1
        self.closed_handle = handle.value
        return self.close_status

    def fake_algorithm_query(self, handle, algorithm, flags):
        self.algorithm_calls += 1
        self.queried_algorithm = algorithm
        return self.algorithm_status


def install_fake_library(monkeypatch, fake_library):
    monkeypatch.setattr(
        "terminator_authority.crypto.windows_cng.ctypes.WinDLL",
        lambda name: fake_library,
    )


def create_open_session(monkeypatch, fake_library):
    install_fake_library(monkeypatch, fake_library)

    session = WindowsCNGProviderSession(
        "Microsoft Software Key Storage Provider"
    )

    session.open()
    return session


def test_provider_opens_successfully(monkeypatch):
    fake = FakeCNGLibrary()
    session = create_open_session(monkeypatch, fake)

    assert session.is_open
    assert fake.open_calls == 1
    assert fake.opened_provider == (
        "Microsoft Software Key Storage Provider"
    )


def test_repeated_open_does_not_create_second_handle(monkeypatch):
    fake = FakeCNGLibrary()
    session = create_open_session(monkeypatch, fake)

    session.open()

    assert session.is_open
    assert fake.open_calls == 1


def test_close_releases_provider_handle(monkeypatch):
    fake = FakeCNGLibrary()
    session = create_open_session(monkeypatch, fake)

    session.close()

    assert not session.is_open
    assert fake.close_calls == 1
    assert fake.closed_handle == 1234


def test_repeated_close_is_safe(monkeypatch):
    fake = FakeCNGLibrary()
    session = create_open_session(monkeypatch, fake)

    session.close()
    session.close()

    assert not session.is_open
    assert fake.close_calls == 1


def test_context_manager_closes_provider(monkeypatch):
    fake = FakeCNGLibrary()
    install_fake_library(monkeypatch, fake)

    session = WindowsCNGProviderSession(
        "Microsoft Software Key Storage Provider"
    )

    with session as opened_session:
        assert opened_session.is_open

    assert not session.is_open
    assert fake.close_calls == 1


def test_provider_open_failure_raises_error(monkeypatch):
    fake = FakeCNGLibrary(open_status=0x80090016)
    install_fake_library(monkeypatch, fake)

    session = WindowsCNGProviderSession(
        "Microsoft Software Key Storage Provider"
    )

    with pytest.raises(ProviderUnavailableError):
        session.open()

    assert not session.is_open
    assert fake.open_calls == 1


def test_provider_close_failure_preserves_handle(monkeypatch):
    fake = FakeCNGLibrary(close_status=0x80090016)
    session = create_open_session(monkeypatch, fake)

    with pytest.raises(ProviderUnavailableError):
        session.close()

    assert session.is_open
    assert fake.close_calls == 1


def test_empty_provider_name_rejected():
    with pytest.raises(ValueError):
        WindowsCNGProviderSession("")


def test_non_windows_environment_rejected(monkeypatch):
    monkeypatch.setattr(
        "terminator_authority.crypto.windows_cng.os.name",
        "posix",
    )

    session = WindowsCNGProviderSession(
        "Microsoft Software Key Storage Provider"
    )

    with pytest.raises(ProviderUnavailableError):
        session.open()


def test_rsa_algorithm_supported(monkeypatch):
    fake = FakeCNGLibrary(algorithm_status=0)
    session = create_open_session(monkeypatch, fake)

    assert session.is_algorithm_supported("RSA") is True
    assert fake.queried_algorithm == "RSA"
    assert fake.algorithm_calls == 1


def test_unsupported_algorithm_returns_false(monkeypatch):
    fake = FakeCNGLibrary(algorithm_status=0x80090008)
    session = create_open_session(monkeypatch, fake)

    assert session.is_algorithm_supported("RSA") is False


def test_unrecognized_algorithm_error_raises(monkeypatch):
    fake = FakeCNGLibrary(algorithm_status=0x80090016)
    session = create_open_session(monkeypatch, fake)

    with pytest.raises(UnsupportedAlgorithmError):
        session.is_algorithm_supported("RSA")


def test_algorithm_query_requires_open_session():
    session = WindowsCNGProviderSession(
        "Microsoft Software Key Storage Provider"
    )

    with pytest.raises(ProviderUnavailableError):
        session.is_algorithm_supported("RSA")


def test_empty_algorithm_name_rejected(monkeypatch):
    fake = FakeCNGLibrary()
    session = create_open_session(monkeypatch, fake)

    with pytest.raises(ValueError):
        session.is_algorithm_supported("")
