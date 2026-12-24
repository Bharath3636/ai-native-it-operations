import pytest
import database

from workspace_admin import (
    provision_user,
    get_workspace_audit_logs
)

from workspace_access import (
    initialize_access_database,
    assign_department_access,
    get_group_memberships,
    get_drive_permissions
)


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_NAME",
        tmp_path / "test_workspace_access.db"
    )

    initialize_access_database()


def create_employee(
    department="Engineering",
    office="San Carlos"
):

    return provision_user(
        email="alex@example.com",
        full_name="Alex Morgan",
        department=department,
        office=office,
        approved=True
    )


def test_approved_access_assignment():

    create_employee()

    result = assign_department_access(
        "alex@example.com",
        approved=True
    )

    assert result["status"] == "Simulated Success"
    assert len(get_group_memberships()) == 2
    assert len(get_drive_permissions()) == 2


def test_unapproved_access_blocked():

    create_employee()

    result = assign_department_access(
        "alex@example.com",
        approved=False
    )

    assert result["status"] == "Blocked"
    assert len(get_group_memberships()) == 0
    assert len(get_drive_permissions()) == 0


def test_engineering_group_assignment():

    create_employee()

    assign_department_access(
        "alex@example.com",
        approved=True
    )

    groups = {
        row["group_email"]
        for row in get_group_memberships()
    }

    assert groups == {
        "engineering@example.com",
        "everyone@example.com"
    }


def test_sales_group_assignment():

    create_employee(department="Sales")

    assign_department_access(
        "alex@example.com",
        approved=True
    )

    groups = {
        row["group_email"]
        for row in get_group_memberships()
    }

    assert groups == {
        "sales@example.com",
        "everyone@example.com"
    }


def test_department_drive_permissions():

    create_employee()

    assign_department_access(
        "alex@example.com",
        approved=True
    )

    permissions = {
        row["drive_name"]: row["role"]
        for row in get_drive_permissions()
    }

    assert permissions["Engineering Resources"] == "Contributor"


def test_company_drive_read_only():

    create_employee()

    assign_department_access(
        "alex@example.com",
        approved=True
    )

    permissions = {
        row["drive_name"]: row["role"]
        for row in get_drive_permissions()
    }

    assert permissions["Company Resources"] == "Viewer"


def test_cross_department_access_prevention():

    create_employee(department="Sales")

    assign_department_access(
        "alex@example.com",
        approved=True
    )

    drives = {
        row["drive_name"]
        for row in get_drive_permissions()
    }

    assert "Engineering Resources" not in drives
    assert "People Operations" not in drives
    assert "IT Operations" not in drives
    assert "Sales Resources" in drives


def test_duplicate_access_prevention():

    create_employee()

    for _ in range(3):

        assign_department_access(
            "alex@example.com",
            approved=True
        )

    assert len(get_group_memberships()) == 2
    assert len(get_drive_permissions()) == 2


def test_nonexistent_user_access():

    result = assign_department_access(
        "unknown@example.com",
        approved=True
    )

    assert result["status"] == "Failed"
    assert len(get_group_memberships()) == 0
    assert len(get_drive_permissions()) == 0


def test_access_assignment_audit():

    create_employee()

    assign_department_access(
        "alex@example.com",
        performed_by="Test Administrator",
        approved=True
    )

    log = get_workspace_audit_logs()[0]

    assert log["action"] == "Assign Department Access"
    assert log["performed_by"] == "Test Administrator"
    assert log["approved"] == 1
    assert log["status"] == "Simulated Success"


def test_blocked_access_audit():

    create_employee()

    assign_department_access(
        "alex@example.com",
        approved=False
    )

    log = get_workspace_audit_logs()[0]

    assert log["approved"] == 0
    assert log["status"] == "Blocked"


def test_shenzhen_employee_access():

    create_employee(
        department="Engineering",
        office="Shenzhen"
    )

    result = assign_department_access(
        "alex@example.com",
        approved=True
    )

    assert result["status"] == "Simulated Success"
    assert len(get_group_memberships()) == 2
    assert len(get_drive_permissions()) == 2