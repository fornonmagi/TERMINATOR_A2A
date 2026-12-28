
from typing import Protocol, runtime_checkable

from .models import (
    KeyMetadata,
    KeySpecification,
    KeyStatus,
    ProviderCapabilities,
)


@runtime_checkable
class CryptographicProvider(Protocol):
    """
    Common contract for all TERMINATOR cryptographic providers.

    Implementations may use Windows CNG, TPM, HSM, or an approved
    managed cryptographic service.

    Private-key material must never be returned through this interface.
    """

    def get_capabilities(self) -> ProviderCapabilities:
        """
        Return capabilities established by provider inspection.

        Advertised-only or unknown capabilities must remain explicitly
        identified as such.
        """
        ...

    def create_key(
        self,
        key_spec: KeySpecification,
    ) -> KeyMetadata:
        """
        Create a key matching an approved key specification.

        The implementation must verify the actual key parameters
        and protection properties before reporting success.
        """
        ...

    def sign(
        self,
        key_id: str,
        data: bytes,
    ) -> bytes:
        """
        Sign data using the identified protected private key.

        Private-key material must remain inside the provider.
        """
        ...

    def verify(
        self,
        public_key: bytes,
        data: bytes,
        signature: bytes,
    ) -> bool:
        """
        Verify a signature using the supplied public key.

        Return False for an invalid signature.
        Raise a verification error for malformed input or
        an unsuccessful verification operation.
        """
        ...

    def get_public_key(
        self,
        key_id: str,
    ) -> bytes:
        """
        Return the public key in a documented serialization format.

        Private-key material must never be returned.
        """
        ...

    def get_key_metadata(
        self,
        key_id: str,
    ) -> KeyMetadata:
        """
        Return provider-verified metadata for an existing key.

        Unknown or unverifiable security properties must not
        be represented as verified.
        """
        ...

    def enable_key(
        self,
        key_id: str,
    ) -> KeyMetadata:
        """Enable a previously disabled key after authorization."""
        ...

    def disable_key(
        self,
        key_id: str,
    ) -> KeyMetadata:
        """Disable a key and prevent further signing operations."""
        ...

    def retire_key(
        self,
        key_id: str,
    ) -> KeyMetadata:
        """Retire a key from new cryptographic operations."""
        ...

    def rotate_key(
        self,
        old_key_id: str,
        new_key_spec: KeySpecification,
    ) -> KeyMetadata:
        """
        Create a replacement key under an approved rotation procedure.

        The implementation must not silently delete or invalidate
        historical public-key verification material.
        """
        ...

    def delete_key(
        self,
        key_id: str,
    ) -> None:
        """
        Delete a key after the caller has independently verified
        authorization and applicable retention requirements.
        """
        ...
