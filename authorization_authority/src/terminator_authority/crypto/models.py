
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
import re


# =========================================================
# EXISTING CRYPTOGRAPHIC ENUMS
# =========================================================

class Algorithm(str, Enum):
    RS256 = "RS256"


class KeyPurpose(str, Enum):
    CREDENTIAL_SIGNING = "credential_signing"
    AUDIT_SIGNING = "audit_signing"
    AGENT_IDENTITY = "agent_identity"


class EnvironmentProfile(str, Enum):
    DEVELOPMENT = "development"
    PRODUCTION = "production"


class ProviderType(str, Enum):
    WINDOWS_CNG = "windows_cng"
    HSM = "hsm"
    MANAGED_CRYPTO_SERVICE = "managed_crypto_service"
    OTHER = "other"


class SigningMechanism(str, Enum):
    RSA_PKCS1_V1_5_SHA256 = "rsa_pkcs1_v1_5_sha256"


class ProtectionLevel(str, Enum):
    SOFTWARE_KSP = "software_ksp"
    TPM = "tpm"
    HSM = "hsm"
    MANAGED_HSM = "managed_hsm"
    OTHER_APPROVED = "other_approved"


class ExportPolicy(str, Enum):
    NON_EXPORTABLE = "non_exportable"
    EXPORTABLE = "exportable"
    UNKNOWN = "unknown"


class CapabilityStatus(str, Enum):
    VERIFIED_SUPPORTED = "verified_supported"
    VERIFIED_UNSUPPORTED = "verified_unsupported"
    ADVERTISED_ONLY = "advertised_only"
    UNKNOWN = "unknown"


class KeyStatus(str, Enum):
    ENABLED = "enabled"
    DISABLED = "disabled"
    REVOKED = "revoked"
    RETIRED = "retired"


# =========================================================
# NEW PROVIDER REGISTRY ENUMS
# =========================================================

class ProviderImplementationClassification(str, Enum):
    HARDWARE = "hardware"
    SOFTWARE = "software"
    MIXED = "mixed"
    UNKNOWN = "unknown"


class ProviderIdentityStatus(str, Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    REVOKED = "revoked"
    RETIRED = "retired"


class ProviderApprovalStatus(str, Enum):
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    SUSPENDED = "suspended"
    REVOKED = "revoked"
    RETIRED = "retired"


class ProviderEvidenceType(str, Enum):
    PROVIDER_REGISTRATION = "provider_registration"
    BINARY_IDENTITY = "binary_identity"
    PUBLISHER_SIGNATURE = "publisher_signature"
    ALGORITHM_SUPPORT = "algorithm_support"
    KEY_SIZE = "key_size"
    SIGNING_MECHANISM = "signing_mechanism"
    PROTECTION_LEVEL = "protection_level"
    PRIVATE_KEY_PROTECTION = "private_key_protection"
    NON_EXPORTABILITY = "non_exportability"
    PERSISTENCE = "persistence"
    ATTESTATION = "attestation"
    OTHER = "other"


# =========================================================
# SHARED VALIDATION HELPERS
# =========================================================

def _require_nonempty(value, description):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{description} cannot be empty.")


def _require_aware_datetime(value, description):
    if not isinstance(value, datetime) or value.tzinfo is None:
        raise ValueError(
            f"{description} must be timezone-aware."
        )


def _require_unique_nonempty_strings(values, description):
    if len(values) != len(set(values)):
        raise ValueError(
            f"{description} cannot contain duplicates."
        )

    for value in values:
        _require_nonempty(value, description)


# =========================================================
# EXISTING CAPABILITY MODELS
# =========================================================

@dataclass(frozen=True, slots=True)
class CapabilitySupport:
    target: str
    status: CapabilityStatus
    evidence: str | None = None

    def __post_init__(self):
        _require_nonempty(self.target, "Capability target")


@dataclass(frozen=True, slots=True)
class ProviderCapabilities:
    provider_id: str
    provider_type: ProviderType
    algorithms: tuple[CapabilitySupport, ...]
    rsa_key_sizes: tuple[CapabilitySupport, ...]
    signing_mechanisms: tuple[CapabilitySupport, ...]
    protection_levels: tuple[CapabilitySupport, ...]
    private_key_protection: CapabilityStatus
    non_exportable_keys: CapabilityStatus
    persistent_keys: CapabilityStatus
    key_rotation: CapabilityStatus
    availability: CapabilityStatus
    observed_at_utc: datetime

    def __post_init__(self):
        _require_nonempty(self.provider_id, "Provider ID")
        _require_aware_datetime(
            self.observed_at_utc,
            "Observation timestamp",
        )


# =========================================================
# NEW PROVIDER EVIDENCE MODEL
# =========================================================

@dataclass(frozen=True, slots=True)
class ProviderEvidence:
    """
    Immutable reference to evidence supporting provider
    identity or capability qualification.

    This model records evidence metadata. It does not
    independently authenticate or validate the evidence.
    """

    evidence_id: str
    provider_id: str
    evidence_type: ProviderEvidenceType
    description: str
    source: str
    observed_at_utc: datetime

    capability_status: CapabilityStatus | None = None
    capability_target: str | None = None
    external_reference: str | None = None
    artifact_sha256: str | None = None

    def __post_init__(self):
        _require_nonempty(self.evidence_id, "Evidence ID")
        _require_nonempty(self.provider_id, "Provider ID")
        _require_nonempty(self.description, "Evidence description")
        _require_nonempty(self.source, "Evidence source")

        _require_aware_datetime(
            self.observed_at_utc,
            "Evidence observation timestamp",
        )

        if self.capability_target is not None:
            _require_nonempty(
                self.capability_target,
                "Capability target",
            )

        if self.external_reference is not None:
            _require_nonempty(
                self.external_reference,
                "External evidence reference",
            )

        if self.artifact_sha256 is not None:
            if not re.fullmatch(
                r"[0-9a-fA-F]{64}",
                self.artifact_sha256,
            ):
                raise ValueError(
                    "Artifact SHA-256 must contain exactly "
                    "64 hexadecimal characters."
                )


# =========================================================
# NEW PROVIDER IDENTITY MODEL
# =========================================================

@dataclass(frozen=True, slots=True)
class ProviderIdentity:
    """
    Describes a discovered cryptographic provider.

    Identity status does not imply trust or approval.
    Environment-specific approval is stored separately.
    """

    provider_id: str
    provider_name: str
    provider_type: ProviderType
    implementation_classification: (
        ProviderImplementationClassification
    )

    first_observed_at_utc: datetime
    last_observed_at_utc: datetime

    identity_status: ProviderIdentityStatus = (
        ProviderIdentityStatus.ACTIVE
    )

    provider_version: str | None = None

    registration_evidence_id: str | None = None
    binary_identity_evidence_id: str | None = None
    publisher_signature_evidence_id: str | None = None

    def __post_init__(self):
        _require_nonempty(self.provider_id, "Provider ID")
        _require_nonempty(self.provider_name, "Provider name")

        _require_aware_datetime(
            self.first_observed_at_utc,
            "First observation timestamp",
        )

        _require_aware_datetime(
            self.last_observed_at_utc,
            "Last observation timestamp",
        )

        if (
            self.last_observed_at_utc
            < self.first_observed_at_utc
        ):
            raise ValueError(
                "Last observation cannot precede first observation."
            )

        if self.provider_version is not None:
            _require_nonempty(
                self.provider_version,
                "Provider version",
            )

        for evidence_id in (
            self.registration_evidence_id,
            self.binary_identity_evidence_id,
            self.publisher_signature_evidence_id,
        ):
            if evidence_id is not None:
                _require_nonempty(
                    evidence_id,
                    "Provider identity evidence ID",
                )


# =========================================================
# NEW ENVIRONMENT-SPECIFIC APPROVAL MODEL
# =========================================================

@dataclass(frozen=True, slots=True)
class ProviderApproval:
    """
    Records trust approval for one provider in one environment.

    Development and production approvals must be separate records.

    Lifecycle transition authorization is enforced by a
    separate service, not by this data model.
    """

    approval_id: str
    provider_id: str
    environment: EnvironmentProfile
    approval_status: ProviderApprovalStatus

    requested_by: str
    created_at_utc: datetime

    approved_capabilities: tuple[CapabilitySupport, ...] = ()
    approved_key_purposes: tuple[KeyPurpose, ...] = ()
    evidence_ids: tuple[str, ...] = ()

    qualification_version: str | None = None

    approved_by: str | None = None
    approved_at_utc: datetime | None = None
    expires_at_utc: datetime | None = None

    suspended_by: str | None = None
    suspension_reason: str | None = None

    revoked_by: str | None = None
    revocation_reason: str | None = None

    def __post_init__(self):
        _require_nonempty(self.approval_id, "Approval ID")
        _require_nonempty(self.provider_id, "Provider ID")
        _require_nonempty(self.requested_by, "Requesting principal")

        _require_aware_datetime(
            self.created_at_utc,
            "Approval creation timestamp",
        )

        _require_unique_nonempty_strings(
            self.evidence_ids,
            "Evidence ID",
        )

        if len(self.approved_key_purposes) != len(
            set(self.approved_key_purposes)
        ):
            raise ValueError(
                "Approved key purposes cannot contain duplicates."
            )

        capability_targets = [
            item.target for item in self.approved_capabilities
        ]

        if len(capability_targets) != len(set(capability_targets)):
            raise ValueError(
                "Approved capability targets cannot contain duplicates."
            )

        if self.qualification_version is not None:
            _require_nonempty(
                self.qualification_version,
                "Qualification version",
            )

        if self.approved_by is not None:
            _require_nonempty(
                self.approved_by,
                "Approving principal",
            )

        if self.suspended_by is not None:
            _require_nonempty(
                self.suspended_by,
                "Suspending principal",
            )

        if self.suspension_reason is not None:
            _require_nonempty(
                self.suspension_reason,
                "Suspension reason",
            )

        if self.revoked_by is not None:
            _require_nonempty(
                self.revoked_by,
                "Revoking principal",
            )

        if self.revocation_reason is not None:
            _require_nonempty(
                self.revocation_reason,
                "Revocation reason",
            )

        if self.approved_at_utc is not None:
            _require_aware_datetime(
                self.approved_at_utc,
                "Approval timestamp",
            )

        if self.expires_at_utc is not None:
            _require_aware_datetime(
                self.expires_at_utc,
                "Approval expiration timestamp",
            )

        if self.approval_status is ProviderApprovalStatus.APPROVED:
            self._validate_approved_record()

    def _validate_approved_record(self):
        """Require evidence before an approval can be represented."""

        if not self.approved_by:
            raise ValueError(
                "Approved records require an approving principal."
            )

        if self.approved_at_utc is None:
            raise ValueError(
                "Approved records require an approval timestamp."
            )

        if not self.qualification_version:
            raise ValueError(
                "Approved records require a qualification version."
            )

        if not self.evidence_ids:
            raise ValueError(
                "Approved records require evidence references."
            )

        if not self.approved_key_purposes:
            raise ValueError(
                "Approved records require at least one key purpose."
            )

        if not self.approved_capabilities:
            raise ValueError(
                "Approved records require qualified capabilities."
            )

        if self.expires_at_utc is not None:
            if self.expires_at_utc <= self.approved_at_utc:
                raise ValueError(
                    "Approval expiration must follow approval time."
                )

        for capability in self.approved_capabilities:
            if (
                capability.status
                is not CapabilityStatus.VERIFIED_SUPPORTED
            ):
                raise ValueError(
                    "Approved capabilities must be verified supported."
                )

            if not capability.evidence or not capability.evidence.strip():
                raise ValueError(
                    "Approved capabilities require supporting evidence."
                )


# =========================================================
# EXISTING KEY SPECIFICATION MODEL
# =========================================================

@dataclass(frozen=True, slots=True)
class KeySpecification:
    key_id: str
    purpose: KeyPurpose
    algorithm: Algorithm
    key_size_bits: int
    signing_mechanism: SigningMechanism
    protection_level: ProtectionLevel
    export_policy: ExportPolicy
    environment_profile: EnvironmentProfile

    def __post_init__(self):
        _require_nonempty(self.key_id, "Key ID")

        if self.key_size_bits <= 0:
            raise ValueError("Key size must be positive.")

        if self.export_policy is not ExportPolicy.NON_EXPORTABLE:
            raise ValueError("Private keys must be non-exportable.")


# =========================================================
# EXISTING KEY METADATA MODEL
# =========================================================

@dataclass(frozen=True, slots=True)
class KeyMetadata:
    key_id: str
    provider_id: str
    purpose: KeyPurpose
    algorithm: Algorithm
    key_size_bits: int
    signing_mechanism: SigningMechanism
    protection_level: ProtectionLevel
    exportability: CapabilityStatus
    protection_status: CapabilityStatus
    status: KeyStatus
    environment_profile: EnvironmentProfile
    created_at_utc: datetime

    def __post_init__(self):
        _require_nonempty(self.key_id, "Key ID")
        _require_nonempty(self.provider_id, "Provider ID")

        if self.key_size_bits <= 0:
            raise ValueError("Key size must be positive.")

        _require_aware_datetime(
            self.created_at_utc,
            "Creation timestamp",
        )
