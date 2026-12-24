import pytest

import database

from approval_governance import (
    initialize_approval_database,
    create_approval_request,
    review_approval_request,
    get_approval_requests,
    get_approval_audit_logs,
    get_approval_summary
)


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_NAME",
        tmp_path / "test_approvals.db"
    )

    initialize_approval_database()


@pytest.fixture
def pending_request():

    return create_approval_request(
        "Remote Wipe",
        "DEV001",
        "Approved employee offboarding",
        "admin@example.com"
    )


def test_empty_environment():

    assert get_approval_requests() == []


def test_request_creation(pending_request):

    assert pending_request["status"] == "Pending"


def test_unique_request_id(pending_request):

    second = create_approval_request(
        "Remote Wipe",
        "DEV001",
        "Security review",
        "admin@example.com"
    )

    assert (
        pending_request["request_id"]
        != second["request_id"]
    )


def test_high_risk_action(pending_request):

    assert pending_request["risk_level"] == "High"


def test_standard_risk_action():

    result = create_approval_request(
        "Remote Lock",
        "DEV001",
        "Security containment",
        "admin@example.com"
    )

    assert result["risk_level"] == "Standard"


def test_invalid_action():

    result = create_approval_request(
        "Unknown Action",
        "DEV001",
        "Testing",
        "admin@example.com"
    )

    assert result["status"] == "Failed"


def test_missing_reason():

    result = create_approval_request(
        "Remote Wipe",
        "DEV001",
        "",
        "admin@example.com"
    )

    assert result["status"] == "Failed"


def test_missing_resource():

    result = create_approval_request(
        "Remote Wipe",
        "",
        "Testing",
        "admin@example.com"
    )

    assert result["status"] == "Failed"


def test_invalid_payload():

    result = create_approval_request(
        "Remote Wipe",
        "DEV001",
        "Testing",
        "admin@example.com",
        payload="invalid"
    )

    assert result["status"] == "Failed"


def test_independent_approval(pending_request):

    result = review_approval_request(
        pending_request["request_id"],
        "security@example.com",
        "Approve",
        "Verified termination evidence"
    )

    assert result["status"] == "Approved"


def test_self_approval_blocked(pending_request):

    result = review_approval_request(
        pending_request["request_id"],
        "admin@example.com",
        "Approve",
        "Self approval attempt"
    )

    assert result["status"] == "Blocked"


def test_case_insensitive_self_approval(pending_request):

    result = review_approval_request(
        pending_request["request_id"],
        "ADMIN@EXAMPLE.COM",
        "Approve",
        "Self approval attempt"
    )

    assert result["status"] == "Blocked"


def test_rejection(pending_request):

    result = review_approval_request(
        pending_request["request_id"],
        "security@example.com",
        "Reject",
        "Insufficient evidence"
    )

    assert result["status"] == "Rejected"


def test_duplicate_review_blocked(pending_request):

    request_id = pending_request["request_id"]

    review_approval_request(
        request_id,
        "security@example.com",
        "Approve",
        "Evidence verified"
    )

    result = review_approval_request(
        request_id,
        "manager@example.com",
        "Reject",
        "Second review"
    )

    assert result["status"] == "Blocked"


def test_unknown_request():

    result = review_approval_request(
        "unknown-request",
        "security@example.com",
        "Approve",
        "Testing"
    )

    assert result["status"] == "Failed"


def test_invalid_decision(pending_request):

    result = review_approval_request(
        pending_request["request_id"],
        "security@example.com",
        "Unknown",
        "Testing"
    )

    assert result["status"] == "Failed"


def test_missing_review_comment(pending_request):

    result = review_approval_request(
        pending_request["request_id"],
        "security@example.com",
        "Approve",
        ""
    )

    assert result["status"] == "Failed"


def test_creation_audit_log(pending_request):

    logs = get_approval_audit_logs()

    assert len(logs) == 1
    assert logs[0]["event"] == "Request Created"


def test_blocked_attempt_audited(pending_request):

    review_approval_request(
        pending_request["request_id"],
        "admin@example.com",
        "Approve",
        "Self approval"
    )

    logs = get_approval_audit_logs()

    assert logs[0]["status"] == "Blocked"


def test_pending_filter(pending_request):

    assert len(get_approval_requests("Pending")) == 1
    assert get_approval_requests("Approved") == []


def test_approval_summary(pending_request):

    summary = get_approval_summary()

    assert summary["total_requests"] == 1
    assert summary["pending_requests"] == 1
    assert summary["high_risk_pending"] == 1


def test_execution_disabled():

    summary = get_approval_summary()

    assert summary["execution_enabled"] is False
    assert summary["independent_review_required"] is True