import pytest
import database

from workspace_admin import (
    initialize_workspace_database,
    provision_user,
    get_workspace_users,
    get_workspace_audit_logs
)


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_NAME",
        tmp_path / "test_workspace.db"
    )

    initialize_workspace_database()


def create_sample_user(approved=True):

    return provision_user(
        email="alex@example.com",
        full_name="Alex Morgan",
        department="Engineering",
        office="San Carlos",
        approved=approved
    )


def test_approved_provisioning():

    result = create_sample_user()

    assert result["status"] == "Simulated Success"
    assert len(get_workspace_users()) == 1
    assert get_workspace_users()[0]["status"] == "Active"


def test_unapproved_provisioning():

    result = create_sample_user(approved=False)

    assert result["status"] == "Blocked"
    assert len(get_workspace_users()) == 0


def test_duplicate_user_prevention():

    create_sample_user()

    result = create_sample_user()

    assert result["status"] == "Skipped"
    assert len(get_workspace_users()) == 1


def test_invalid_department():

    with pytest.raises(ValueError):

        provision_user(
            "alex@example.com",
            "Alex Morgan",
            "Unknown Department",
            "San Carlos",
            approved=True
        )


def test_invalid_office():

    with pytest.raises(ValueError):

        provision_user(
            "alex@example.com",
            "Alex Morgan",
            "Engineering",
            "Unknown Office",
            approved=True
        )


def test_nonfictional_domain_rejected():

    with pytest.raises(ValueError):

        provision_user(
            "alex@company.com",
            "Alex Morgan",
            "Engineering",
            "San Carlos",
            approved=True
        )


def test_mfa_default_status():

    create_sample_user()

    user = get_workspace_users()[0]

    assert user["mfa_enabled"] == 0


def test_license_assignment():

    create_sample_user()

    user = get_workspace_users()[0]

    assert user["license_assigned"] == 1


def test_workspace_audit_logging():

    create_sample_user()

    logs = get_workspace_audit_logs()

    assert len(logs) == 1
    assert logs[0]["action"] == "Provision User"
    assert logs[0]["approved"] == 1
    assert logs[0]["status"] == "Simulated Success"


def test_blocked_action_audit():

    create_sample_user(approved=False)

    logs = get_workspace_audit_logs()

    assert len(logs) == 1
    assert logs[0]["approved"] == 0
    assert logs[0]["status"] == "Blocked"


def test_shenzhen_office_provisioning():

    result = provision_user(
        "sam@example.com",
        "Sam Chen",
        "Engineering",
        "Shenzhen",
        approved=True
    )

    assert result["status"] == "Simulated Success"
    assert get_workspace_users()[0]["office"] == "Shenzhen"


def test_email_normalization():

    provision_user(
        " ALEX@EXAMPLE.COM ",
        "Alex Morgan",
        "Engineering",
        "San Carlos",
        approved=True
    )

    assert get_workspace_users()[0]["email"] == "alex@example.com"