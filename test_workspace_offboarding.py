import pytest
import sqlite3
import database

from workspace_admin import (
    provision_user,
    get_workspace_users,
    get_workspace_audit_logs
)

from workspace_access import (
    assign_department_access,
    get_group_memberships,
    get_drive_permissions
)

from workspace_offboarding import (
    initialize_offboarding_database,
    offboard_workspace_user,
    get_offboarding_logs
)


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_NAME",
        tmp_path / "test_offboarding.db"
    )

    initialize_offboarding_database()


def create_employee():

    provision_user(
        "alex@example.com",
        "Alex Morgan",
        "Engineering",
        "San Carlos",
        approved=True
    )

    assign_department_access(
        "alex@example.com",
        approved=True
    )


def test_approved_offboarding():

    create_employee()

    result = offboard_workspace_user(
        "alex@example.com",
        approved=True
    )

    assert result["status"] == "Simulated Success"


def test_account_suspension():

    create_employee()

    offboard_workspace_user(
        "alex@example.com",
        approved=True
    )

    assert get_workspace_users()[0]["status"] == "Suspended"


def test_group_membership_removal():

    create_employee()

    result = offboard_workspace_user(
        "alex@example.com",
        approved=True
    )

    assert result["groups_removed"] == 2
    assert len(get_group_memberships()) == 0


def test_shared_drive_revocation():

    create_employee()

    result = offboard_workspace_user(
        "alex@example.com",
        approved=True
    )

    assert result["drives_removed"] == 2
    assert len(get_drive_permissions()) == 0


def test_license_reclamation():

    create_employee()

    result = offboard_workspace_user(
        "alex@example.com",
        approved=True
    )

    assert result["licenses_reclaimed"] == 1
    assert get_workspace_users()[0]["license_assigned"] == 0


def test_session_revocation_simulation():

    create_employee()

    result = offboard_workspace_user(
        "alex@example.com",
        approved=True
    )

    assert result["session_revocation_simulated"] is True


def test_unauthorized_offboarding():

    create_employee()

    result = offboard_workspace_user(
        "alex@example.com",
        approved=False
    )

    assert result["status"] == "Blocked"
    assert get_workspace_users()[0]["status"] == "Active"
    assert len(get_group_memberships()) == 2
    assert len(get_drive_permissions()) == 2
    assert get_workspace_users()[0]["license_assigned"] == 1


def test_duplicate_offboarding():

    create_employee()

    offboard_workspace_user(
        "alex@example.com",
        approved=True
    )

    result = offboard_workspace_user(
        "alex@example.com",
        approved=True
    )

    assert result["status"] == "Skipped"
    assert len(get_offboarding_logs()) == 1


def test_unknown_employee():

    result = offboard_workspace_user(
        "unknown@example.com",
        approved=True
    )

    assert result["status"] == "Failed"


def test_offboarding_audit_log():

    create_employee()

    offboard_workspace_user(
        "alex@example.com",
        performed_by="Security Administrator",
        approved=True
    )

    log = get_workspace_audit_logs()[0]

    assert log["action"] == "Offboard User"
    assert log["performed_by"] == "Security Administrator"
    assert log["approved"] == 1
    assert log["status"] == "Simulated Success"


def test_offboarding_evidence():

    create_employee()

    offboard_workspace_user(
        "alex@example.com",
        approved=True
    )

    evidence = get_offboarding_logs()[0]

    assert evidence["groups_removed"] == 2
    assert evidence["drives_removed"] == 2
    assert evidence["licenses_reclaimed"] == 1
    assert evidence["sessions_revoked"] == 1


def test_suspended_user_access_blocked():

    create_employee()

    offboard_workspace_user(
        "alex@example.com",
        approved=True
    )

    result = assign_department_access(
        "alex@example.com",
        approved=True
    )

    assert result["status"] == "Failed"
    assert len(get_group_memberships()) == 0
    assert len(get_drive_permissions()) == 0


def test_suspended_user_reprovision_blocked():

    create_employee()

    offboard_workspace_user(
        "alex@example.com",
        approved=True
    )

    result = provision_user(
        "alex@example.com",
        "Alex Morgan",
        "Engineering",
        "San Carlos",
        approved=True
    )

    assert result["status"] == "Skipped"
    assert get_workspace_users()[0]["status"] == "Suspended"


def test_other_employee_access_preserved():

    create_employee()

    provision_user(
        "sam@example.com",
        "Sam Chen",
        "Sales",
        "Shenzhen",
        approved=True
    )

    assign_department_access(
        "sam@example.com",
        approved=True
    )

    offboard_workspace_user(
        "alex@example.com",
        approved=True
    )

    memberships = get_group_memberships()
    permissions = get_drive_permissions()

    assert len(memberships) == 2
    assert len(permissions) == 2

    assert all(
        row["email"] == "sam@example.com"
        for row in memberships
    )

    assert all(
        row["email"] == "sam@example.com"
        for row in permissions
    )


def test_transaction_rollback():

    create_employee()

    with database.get_connection() as conn:

        conn.execute("""
            CREATE TRIGGER simulate_offboarding_failure
            BEFORE INSERT ON workspace_offboarding_logs
            BEGIN
                SELECT RAISE(ABORT, 'Simulated failure');
            END
        """)

    with pytest.raises(sqlite3.IntegrityError):

        offboard_workspace_user(
            "alex@example.com",
            approved=True
        )

    user = get_workspace_users()[0]

    assert user["status"] == "Active"
    assert user["license_assigned"] == 1
    assert len(get_group_memberships()) == 2
    assert len(get_drive_permissions()) == 2
    assert len(get_offboarding_logs()) == 0

    assert not any(
        log["action"] == "Offboard User"
        for log in get_workspace_audit_logs()
    )