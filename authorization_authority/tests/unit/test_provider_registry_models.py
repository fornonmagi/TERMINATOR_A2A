
from datetime import datetime, timedelta, timezone

import pytest

from terminator_authority.crypto.models import (
    CapabilityStatus,
    CapabilitySupport,
    EnvironmentProfile,
    KeyPurpose,
    ProviderApproval,
    ProviderApprovalStatus,
    ProviderEvidence,
    ProviderEvidenceType,
    ProviderIdentity,
    ProviderIdentityStatus,
    ProviderImplementationClassification,
    ProviderType,
)


NOW = datetime(2026, 11, 11, 12, 0, tzinfo=timezone.utc)


def make_identity(**overrides):
    values = {
        "provider_id": "provider-test-001",
        "provider_name": "Test Crypto Provider",
        "provider_type": ProviderType.WINDOWS_CNG,
        "implementation_classification": (
            ProviderImplementationClassification.SOFTWARE
        ),
        "first_observed_at_utc": NOW,
        "last_observed_at_utc": NOW,
    }
    values.update(overrides)
    return ProviderIdentity(**values)


def make_evidence(**overrides):
    values = {
        "evidence_id": "evidence-001",
        "provider_id": "provider-test-001",
        "evidence_type": ProviderEvidenceType.BINARY_IDENTITY,
        "description": "Provider binary inspection",
        "source": "Local diagnostic inspection",
        "observed_at_utc": NOW,
    }
    values.update(overrides)
    return ProviderEvidence(**values)


def make_approval(**overrides):
    values = {
        "approval_id": "approval-dev-001",
        "provider_id": "provider-test-001",
        "environment": EnvironmentProfile.DEVELOPMENT,
        "approval_status": ProviderApprovalStatus.PENDING_REVIEW,
        "requested_by": "LOCAL_ADMIN",
        "created_at_utc": NOW,
    }
    values.update(overrides)
    return ProviderApproval(**values)


def make_approved_record(**overrides):
    values = {
        "approval_id": "approval-dev-002",
        "provider_id": "provider-test-001",
        "environment": EnvironmentProfile.DEVELOPMENT,
        "approval_status": ProviderApprovalStatus.APPROVED,
        "requested_by": "LOCAL_ADMIN",
        "created_at_utc": NOW,
        "approved_by": "AUTHORIZED_ADMIN",
        "approved_at_utc": NOW + timedelta(minutes=1),
        "qualification_version": "1.0",
        "evidence_ids": ("evidence-001",),
        "approved_key_purposes": (
            KeyPurpose.CREDENTIAL_SIGNING,
        ),
        "approved_capabilities": (
            CapabilitySupport(
                target="RSA-2048",
                status=CapabilityStatus.VERIFIED_SUPPORTED,
                evidence="evidence-001",
            ),
        ),
    }
    values.update(overrides)
    return ProviderApproval(**values)


# =========================================================
# PROVIDER IDENTITY TESTS
# =========================================================

def test_provider_identity_creation():
    identity = make_identity()

    assert identity.provider_id == "provider-test-001"
    assert identity.identity_status is ProviderIdentityStatus.ACTIVE


def test_provider_identity_rejects_empty_id():
    with pytest.raises(ValueError):
        make_identity(provider_id=" ")


def test_provider_identity_rejects_empty_name():
    with pytest.raises(ValueError):
        make_identity(provider_name="")


def test_provider_identity_rejects_naive_timestamp():
    with pytest.raises(ValueError):
        make_identity(
            first_observed_at_utc=datetime(2026, 11, 11, 12, 0)
        )


def test_provider_identity_rejects_reversed_observation_times():
    with pytest.raises(ValueError):
        make_identity(
            first_observed_at_utc=NOW,
            last_observed_at_utc=NOW - timedelta(seconds=1),
        )


# =========================================================
# PROVIDER EVIDENCE TESTS
# =========================================================

def test_provider_evidence_creation():
    evidence = make_evidence()

    assert evidence.evidence_id == "evidence-001"
    assert evidence.provider_id == "provider-test-001"


def test_provider_evidence_rejects_empty_description():
    with pytest.raises(ValueError):
        make_evidence(description=" ")


def test_provider_evidence_rejects_naive_timestamp():
    with pytest.raises(ValueError):
        make_evidence(
            observed_at_utc=datetime(2026, 11, 11, 12, 0)
        )


def test_provider_evidence_rejects_invalid_sha256():
    with pytest.raises(ValueError):
        make_evidence(artifact_sha256="not-a-valid-hash")


def test_provider_evidence_accepts_valid_sha256():
    evidence = make_evidence(artifact_sha256="a" * 64)

    assert evidence.artifact_sha256 == "a" * 64


# =========================================================
# PENDING APPROVAL TESTS
# =========================================================

def test_pending_approval_creation():
    approval = make_approval()

    assert (
        approval.approval_status
        is ProviderApprovalStatus.PENDING_REVIEW
    )
    assert approval.environment is EnvironmentProfile.DEVELOPMENT


def test_pending_approval_does_not_require_approval_evidence():
    approval = make_approval()

    assert approval.evidence_ids == ()
    assert approval.approved_by is None


def test_approval_rejects_duplicate_evidence_ids():
    with pytest.raises(ValueError):
        make_approval(
            evidence_ids=("evidence-001", "evidence-001")
        )


def test_approval_rejects_duplicate_key_purposes():
    with pytest.raises(ValueError):
        make_approval(
            approved_key_purposes=(
                KeyPurpose.CREDENTIAL_SIGNING,
                KeyPurpose.CREDENTIAL_SIGNING,
            )
        )


def test_approval_rejects_duplicate_capability_targets():
    duplicate_capability = CapabilitySupport(
        target="RSA-2048",
        status=CapabilityStatus.VERIFIED_SUPPORTED,
        evidence="evidence-001",
    )

    with pytest.raises(ValueError):
        make_approval(
            approved_capabilities=(
                duplicate_capability,
                duplicate_capability,
            )
        )


# =========================================================
# ENVIRONMENT SEPARATION TESTS
# =========================================================

def test_development_and_production_approvals_are_separate():
    development = make_approval(
        approval_id="approval-development",
        environment=EnvironmentProfile.DEVELOPMENT,
    )

    production = make_approval(
        approval_id="approval-production",
        environment=EnvironmentProfile.PRODUCTION,
    )

    assert development.provider_id == production.provider_id
    assert development.environment is EnvironmentProfile.DEVELOPMENT
    assert production.environment is EnvironmentProfile.PRODUCTION
    assert development.approval_id != production.approval_id


# =========================================================
# APPROVED RECORD TESTS
# =========================================================

def test_complete_approved_record_is_accepted():
    approval = make_approved_record()

    assert approval.approval_status is ProviderApprovalStatus.APPROVED
    assert approval.approved_by == "AUTHORIZED_ADMIN"


def test_approved_record_requires_approver():
    with pytest.raises(ValueError):
        make_approved_record(approved_by=None)


def test_approved_record_requires_approval_timestamp():
    with pytest.raises(ValueError):
        make_approved_record(approved_at_utc=None)


def test_approved_record_requires_qualification_version():
    with pytest.raises(ValueError):
        make_approved_record(qualification_version=None)


def test_approved_record_requires_evidence():
    with pytest.raises(ValueError):
        make_approved_record(evidence_ids=())


def test_approved_record_requires_key_purpose():
    with pytest.raises(ValueError):
        make_approved_record(approved_key_purposes=())


def test_approved_record_requires_capabilities():
    with pytest.raises(ValueError):
        make_approved_record(approved_capabilities=())


def test_approved_record_rejects_unverified_capability():
    capability = CapabilitySupport(
        target="RSA-3072",
        status=CapabilityStatus.UNKNOWN,
        evidence="evidence-001",
    )

    with pytest.raises(ValueError):
        make_approved_record(
            approved_capabilities=(capability,)
        )


def test_approved_record_requires_capability_evidence():
    capability = CapabilitySupport(
        target="RSA-2048",
        status=CapabilityStatus.VERIFIED_SUPPORTED,
        evidence=None,
    )

    with pytest.raises(ValueError):
        make_approved_record(
            approved_capabilities=(capability,)
        )


def test_approved_record_rejects_expiration_before_approval():
    with pytest.raises(ValueError):
        make_approved_record(
            expires_at_utc=NOW
        )


def test_approved_record_accepts_future_expiration():
    approval = make_approved_record(
        expires_at_utc=NOW + timedelta(days=30)
    )

    assert approval.expires_at_utc == NOW + timedelta(days=30)


# =========================================================
# IMMUTABILITY TESTS
# =========================================================

def test_provider_identity_is_immutable():
    identity = make_identity()

    with pytest.raises(AttributeError):
        identity.provider_name = "Changed Provider"


def test_provider_evidence_is_immutable():
    evidence = make_evidence()

    with pytest.raises(AttributeError):
        evidence.description = "Changed evidence"


def test_provider_approval_is_immutable():
    approval = make_approval()

    with pytest.raises(AttributeError):
        approval.provider_id = "changed-provider"
