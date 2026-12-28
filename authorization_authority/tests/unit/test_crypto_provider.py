
import sys

sys.path.insert(
    0,
    r"D:\Terminator_A2A\authorization_authority\src",
)

from terminator_authority.crypto.provider import CryptographicProvider


class CompleteTestProvider:
    def get_capabilities(self):
        pass

    def create_key(self, key_spec):
        pass

    def sign(self, key_id, data):
        pass

    def verify(self, public_key, data, signature):
        pass

    def get_public_key(self, key_id):
        pass

    def get_key_metadata(self, key_id):
        pass

    def enable_key(self, key_id):
        pass

    def disable_key(self, key_id):
        pass

    def retire_key(self, key_id):
        pass

    def rotate_key(self, old_key_id, new_key_spec):
        pass

    def delete_key(self, key_id):
        pass


class IncompleteTestProvider:
    def get_capabilities(self):
        pass

    def sign(self, key_id, data):
        pass


def test_complete_provider_satisfies_protocol():
    provider = CompleteTestProvider()

    assert isinstance(provider, CryptographicProvider)


def test_incomplete_provider_does_not_satisfy_protocol():
    provider = IncompleteTestProvider()

    assert not isinstance(provider, CryptographicProvider)


def test_all_required_operations_are_defined():
    required_methods = {
        "get_capabilities",
        "create_key",
        "sign",
        "verify",
        "get_public_key",
        "get_key_metadata",
        "enable_key",
        "disable_key",
        "retire_key",
        "rotate_key",
        "delete_key",
    }

    for method in required_methods:
        assert hasattr(CryptographicProvider, method)


def test_private_key_export_is_not_an_interface_operation():
    assert not hasattr(CryptographicProvider, "export_private_key")
    assert not hasattr(CryptographicProvider, "get_private_key")
