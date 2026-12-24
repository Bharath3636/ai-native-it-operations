import pytest

import database

from execution_gateway import (
    initialize_execution_gateway,
    execute_approved_request,
    get_execution_logs,
    get_execution_summary
)

from approval_governance import (
    create_approval_request,
    review_approval_request,
    get_approval_audit_logs
)

from workspace_admin import (
    provision_user,
    get_workspace_users
)

from endpoint_management import (
    enroll_device,
    get_managed_devices
)


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_NAME",
        tmp_path / "test_gateway.db"
    )

    initialize_execution_gateway()


@pytest.fixture
def sample_device():

    provision_user(
        "alice@example.com",
        "Alice Example",
        "IT",
        "San Carlos",
        approved=True
    )

    enroll_device(
        "DEV001",
        "SERIAL001",
        "LAPTOP001",
        "alice@example.com",
        "Windows",
        approved=True
    )


def create_request(
    action="Remote Lock",
    resource="DEV001",
    payload=None
):

    return create_approval_request(
        action,
        resource,
        "Administrative security review",
        "admin@example.com",
        payload=payload
    )["request_id"]


def approve_request(request_id):

    return review_approval_request(
        request_id,
        "security@example.com",
        "Approve",
        "Evidence verified"
    )


def execute_request(request_id):

    return execute_approved_request(
        request_id,
        "operator@example.com"
    )


# 1. Empty execution inventory

def test_empty_execution_inventory():

    assert get_execution_logs() == []


# 2. Unknown approval request

def test_unknown_request():

    result = execute_request("unknown-request")

    assert result["status"] == "Failed"


# 3. Pending request blocked

def test_pending_request_blocked():

    request_id = create_request()

    result = execute_request(request_id)

    assert result["status"] == "Blocked"


# 4. Rejected request blocked

def test_rejected_request_blocked():

    request_id = create_request()

    review_approval_request(
        request_id,
        "security@example.com",
        "Reject",
        "Insufficient evidence"
    )

    result = execute_request(request_id)

    assert result["status"] == "Blocked"


# 5. Self-approved request cannot execute

def test_self_approval_blocked():

    request_id = create_request()

    review = review_approval_request(
        request_id,
        "admin@example.com",
        "Approve",
        "Self approval attempt"
    )

    assert review["status"] == "Blocked"

    result = execute_request(request_id)

    assert result["status"] == "Blocked"


# 6. Approved remote lock

def test_approved_remote_lock(sample_device):

    request_id = create_request()

    approve_request(request_id)

    result = execute_request(request_id)

    assert result["status"] == "Completed"
    assert get_managed_devices()[0]["status"] == "Locked"


# 7. Pending request does not modify device

def test_pending_request_no_state_change(sample_device):

    request_id = create_request()

    execute_request(request_id)

    assert get_managed_devices()[0]["status"] == "Enrolled"


# 8. Duplicate execution prevented

def test_duplicate_execution(sample_device):

    request_id = create_request()

    approve_request(request_id)

    first = execute_request(request_id)
    second = execute_request(request_id)

    assert first["status"] == "Completed"
    assert second["status"] == "Blocked"


# 9. Remote wipe confirmation required

def test_wipe_confirmation_required(sample_device):

    request_id = create_request(
        action="Remote Wipe"
    )

    approve_request(request_id)

    result = execute_request(request_id)

    assert result["status"] == "Requires Review"
    assert get_managed_devices()[0]["status"] == "Enrolled"


# 10. Approved remote wipe

def test_approved_remote_wipe(sample_device):

    request_id = create_request(
        action="Remote Wipe",
        payload={
            "confirmation": "WIPE DEV001"
        }
    )

    approve_request(request_id)

    result = execute_request(request_id)

    assert result["status"] == "Completed"
    assert get_managed_devices()[0]["status"] == "Wiped"


# 11. Incorrect wipe confirmation

def test_incorrect_wipe_confirmation(sample_device):

    request_id = create_request(
        action="Remote Wipe",
        payload={
            "confirmation": "WIPE DEV999"
        }
    )

    approve_request(request_id)

    result = execute_request(request_id)

    assert result["status"] == "Requires Review"
    assert get_managed_devices()[0]["status"] == "Enrolled"


# 12. Approved employee provisioning

def test_approved_user_provisioning():

    request_id = create_request(
        action="Provision User",
        resource="bob@example.com",
        payload={
            "full_name": "Bob Example",
            "department": "Engineering",
            "office": "Shenzhen"
        }
    )

    approve_request(request_id)

    result = execute_request(request_id)

    assert result["status"] == "Completed"

    users = get_workspace_users()

    assert len(users) == 1
    assert users[0]["email"] == "bob@example.com"


# 13. Missing provisioning parameters

def test_missing_provisioning_parameters():

    request_id = create_request(
        action="Provision User",
        resource="bob@example.com",
        payload={}
    )

    approve_request(request_id)

    result = execute_request(request_id)

    assert result["status"] == "Requires Review"
    assert get_workspace_users() == []


# 14. Approved employee offboarding

def test_approved_offboarding(sample_device):

    request_id = create_request(
        action="Offboard User",
        resource="alice@example.com"
    )

    approve_request(request_id)

    result = execute_request(request_id)

    assert result["status"] == "Completed"
    assert get_workspace_users()[0]["status"] == "Suspended"


# 15. Unknown device requires review

def test_unknown_device():

    request_id = create_request(
        resource="DEV999"
    )

    approve_request(request_id)

    result = execute_request(request_id)

    assert result["status"] == "Requires Review"


# 16. Empty executor rejected

def test_empty_executor():

    request_id = create_request()

    result = execute_approved_request(
        request_id,
        ""
    )

    assert result["status"] == "Failed"


# 17. Invalid executor rejected

def test_invalid_executor():

    request_id = create_request()

    result = execute_approved_request(
        request_id,
        None
    )

    assert result["status"] == "Failed"


# 18. Execution evidence recorded

def test_execution_evidence(sample_device):

    request_id = create_request()

    approve_request(request_id)

    execute_request(request_id)

    logs = get_execution_logs()

    assert len(logs) == 1
    assert logs[0]["request_id"] == request_id
    assert logs[0]["status"] == "Completed"
    assert logs[0]["completed_at"] is not None


# 19. Unauthorized attempt audited

def test_unauthorized_attempt_audited():

    request_id = create_request()

    execute_request(request_id)

    logs = get_approval_audit_logs()

    assert any(
        log["event"] == "Unauthorized Execution Attempt"
        for log in logs
    )


# 20. Replay attempt audited

def test_replay_attempt_audited(sample_device):

    request_id = create_request()

    approve_request(request_id)

    execute_request(request_id)
    execute_request(request_id)

    logs = get_approval_audit_logs()

    assert any(
        log["event"] == "Replay Attempt"
        for log in logs
    )


# 21. Execution summary

def test_execution_summary(sample_device):

    request_id = create_request()

    approve_request(request_id)

    execute_request(request_id)

    summary = get_execution_summary()

    assert summary["total_executions"] == 1
    assert summary["completed_executions"] == 1
    assert summary["executions_in_progress"] == 0


# 22. Failed execution cannot automatically retry

def test_failed_execution_replay_blocked():

    request_id = create_request(
        resource="DEV999"
    )

    approve_request(request_id)

    first = execute_request(request_id)
    second = execute_request(request_id)

    assert first["status"] == "Requires Review"
    assert second["status"] == "Blocked"


# 23. Simulation explicitly identified

def test_simulation_mode():

    summary = get_execution_summary()

    assert summary["environment"] == "Simulation"


# 24. Approval and replay safeguards

def test_security_safeguards():

    summary = get_execution_summary()

    assert summary["approval_required"] is True
    assert summary["replay_prevention"] is True


# 25. Blocked requests create no execution record

def test_blocked_request_no_execution_record():

    request_id = create_request()

    execute_request(request_id)

    assert get_execution_logs() == []