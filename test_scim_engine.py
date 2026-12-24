import pytest
import json
import database
import scim_engine

from workspace_admin import get_workspace_users

from workspace_access import (
    get_group_memberships,
    get_drive_permissions
)

from workspace_offboarding import get_offboarding_logs

from scim_engine import (
    initialize_scim_database,
    process_scim_event,
    get_scim_events
)


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_NAME",
        tmp_path / "test_scim.db"
    )

    initialize_scim_database()


def hire_employee(
    event_id="HR-001",
    email="alex@example.com",
    department="Engineering",
    office="San Carlos",
    approved=True
):

    return process_scim_event(
        event_id=event_id,
        event_type="Employee Hired",
        email=email,
        full_name="Test Employee",
        department=department,
        office=office,
        approved=approved
    )


def terminate_employee(
    event_id="HR-002",
    email="alex@example.com",
    approved=True
):

    return process_scim_event(
        event_id=event_id,
        event_type="Employee Terminated",
        email=email,
        approved=approved
    )


def test_successful_onboarding():

    result = hire_employee()

    assert result["status"] == "Completed"
    assert len(get_workspace_users()) == 1
    assert get_workspace_users()[0]["status"] == "Active"


def test_automatic_group_assignment():

    hire_employee()

    groups = get_group_memberships()

    assert len(groups) == 2

    assert any(
        group["group_email"] == "engineering@example.com"
        for group in groups
    )


def test_automatic_drive_assignment():

    hire_employee()

    drives = get_drive_permissions()

    assert len(drives) == 2

    assert any(
        drive["drive_name"] == "Engineering Resources"
        and drive["role"] == "Contributor"
        for drive in drives
    )


def test_automatic_license_assignment():

    hire_employee()

    assert get_workspace_users()[0]["license_assigned"] == 1


def test_successful_offboarding():

    hire_employee()

    result = terminate_employee()

    assert result["status"] == "Completed"
    assert get_workspace_users()[0]["status"] == "Suspended"
    assert get_workspace_users()[0]["license_assigned"] == 0
    assert get_group_memberships() == []
    assert get_drive_permissions() == []
    assert len(get_offboarding_logs()) == 1


def test_onboarding_requires_approval():

    result = hire_employee(approved=False)

    assert result["status"] == "Blocked"
    assert get_workspace_users() == []
    assert get_group_memberships() == []


def test_offboarding_requires_approval():

    hire_employee()

    result = terminate_employee(approved=False)

    assert result["status"] == "Blocked"
    assert get_workspace_users()[0]["status"] == "Active"
    assert len(get_group_memberships()) == 2
    assert len(get_drive_permissions()) == 2


def test_blocked_event_can_be_approved():

    first = hire_employee(approved=False)

    assert first["status"] == "Blocked"

    second = hire_employee(approved=True)

    assert second["status"] == "Completed"
    assert len(get_workspace_users()) == 1
    assert len(get_scim_events()) == 1


def test_duplicate_event_prevention():

    hire_employee()

    result = hire_employee()

    assert result["status"] == "Skipped"
    assert len(get_workspace_users()) == 1
    assert len(get_group_memberships()) == 2
    assert len(get_scim_events()) == 1


def test_conflicting_event_id():

    hire_employee()

    result = hire_employee(
        email="sam@example.com"
    )

    assert result["status"] == "Failed"
    assert len(get_workspace_users()) == 1


def test_unsupported_event():

    with pytest.raises(ValueError):

        process_scim_event(
            event_id="HR-003",
            event_type="Unknown Event",
            email="alex@example.com",
            approved=True
        )


def test_unknown_employee_offboarding():

    result = terminate_employee(
        email="unknown@example.com"
    )

    assert result["status"] == "Requires Review"


def test_multi_office_onboarding():

    result = hire_employee(
        department="Sales",
        office="Shenzhen"
    )

    assert result["status"] == "Completed"

    user = get_workspace_users()[0]

    assert user["office"] == "Shenzhen"
    assert user["department"] == "Sales"

    assert any(
        group["group_email"] == "sales@example.com"
        for group in get_group_memberships()
    )


def test_partial_failure_requires_review(monkeypatch):

    def simulate_failure(*args, **kwargs):

        raise RuntimeError(
            "Simulated access provisioning failure"
        )

    monkeypatch.setattr(
        scim_engine,
        "assign_department_access",
        simulate_failure
    )

    result = hire_employee()

    assert result["status"] == "Requires Review"

    assert len(get_workspace_users()) == 1
    assert get_group_memberships() == []
    assert get_drive_permissions() == []

    event = get_scim_events()[0]

    assert event["status"] == "Requires Review"

    retry = hire_employee()

    assert retry["status"] == "Requires Review"


def test_persistent_lifecycle_evidence():

    hire_employee()

    events = get_scim_events()

    assert len(events) == 1

    event = events[0]

    assert event["event_id"] == "HR-001"
    assert event["approved"] == 1
    assert event["status"] == "Completed"

    evidence = json.loads(event["result"])

    assert evidence["status"] == "Completed"
    assert len(evidence["results"]) == 2