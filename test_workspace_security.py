import pytest
import database

from workspace_admin import (
    provision_user,
    get_workspace_users,
    get_workspace_audit_logs
)

from workspace_offboarding import (
    initialize_offboarding_database,
    offboard_workspace_user
)

from workspace_security import (
    initialize_security_database,
    update_mfa_status,
    scan_identity_risks,
    get_security_summary
)


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_NAME",
        tmp_path / "test_security.db"
    )

    initialize_offboarding_database()
    initialize_security_database()


def create_employee(
    email="alex@example.com",
    department="Engineering",
    office="San Carlos"
):

    return provision_user(
        email,
        "Test Employee",
        department,
        office,
        approved=True
    )


def test_enable_mfa():

    create_employee()

    result = update_mfa_status(
        "alex@example.com",
        True,
        approved=True
    )

    assert result["status"] == "Simulated Success"
    assert get_workspace_users()[0]["mfa_enabled"] == 1


def test_disable_mfa():

    create_employee()

    update_mfa_status(
        "alex@example.com",
        True,
        approved=True
    )

    result = update_mfa_status(
        "alex@example.com",
        False,
        approved=True
    )

    assert result["status"] == "Simulated Success"
    assert get_workspace_users()[0]["mfa_enabled"] == 0


def test_unauthorized_mfa_change():

    create_employee()

    result = update_mfa_status(
        "alex@example.com",
        True,
        approved=False
    )

    assert result["status"] == "Blocked"
    assert get_workspace_users()[0]["mfa_enabled"] == 0


def test_duplicate_mfa_update():

    create_employee()

    update_mfa_status(
        "alex@example.com",
        True,
        approved=True
    )

    result = update_mfa_status(
        "alex@example.com",
        True,
        approved=True
    )

    assert result["status"] == "Skipped"


def test_unknown_user():

    result = update_mfa_status(
        "unknown@example.com",
        True,
        approved=True
    )

    assert result["status"] == "Failed"


def test_invalid_mfa_value():

    create_employee()

    with pytest.raises(ValueError):

        update_mfa_status(
            "alex@example.com",
            "enabled",
            approved=True
        )


def test_missing_mfa_detection():

    create_employee()

    findings = scan_identity_risks()

    assert len(findings) == 1
    assert findings[0]["finding"] == "MFA Not Enabled"
    assert findings[0]["severity"] == "High"


def test_it_department_critical_risk():

    create_employee(department="IT")

    findings = scan_identity_risks()

    assert findings[0]["severity"] == "Critical"


def test_compliant_user_no_findings():

    create_employee()

    update_mfa_status(
        "alex@example.com",
        True,
        approved=True
    )

    assert scan_identity_risks() == []


def test_mfa_compliance_percentage():

    create_employee("alex@example.com")
    create_employee("sam@example.com")

    update_mfa_status(
        "alex@example.com",
        True,
        approved=True
    )

    summary = get_security_summary()

    assert summary["active_users"] == 2
    assert summary["mfa_enabled_users"] == 1
    assert summary["mfa_missing_users"] == 1
    assert summary["mfa_compliance_percentage"] == 50.0


def test_empty_directory_compliance():

    summary = get_security_summary()

    assert summary["total_users"] == 0
    assert summary["active_users"] == 0
    assert summary["mfa_compliance_percentage"] is None


def test_suspended_user_excluded():

    create_employee()

    offboard_workspace_user(
        "alex@example.com",
        approved=True
    )

    summary = get_security_summary()

    assert summary["active_users"] == 0
    assert summary["suspended_users"] == 1
    assert scan_identity_risks() == []

    result = update_mfa_status(
        "alex@example.com",
        True,
        approved=True
    )

    assert result["status"] == "Failed"


def test_license_risk_detection():

    create_employee()

    with database.get_connection() as conn:

        conn.execute("""
            UPDATE workspace_users
            SET license_assigned = 0
            WHERE email = ?
        """, ("alex@example.com",))

    findings = scan_identity_risks()

    assert any(
        finding["finding"] == "Missing Workspace License"
        for finding in findings
    )

    offboard_workspace_user(
        "alex@example.com",
        approved=True
    )

    with database.get_connection() as conn:

        conn.execute("""
            UPDATE workspace_users
            SET license_assigned = 1
            WHERE email = ?
        """, ("alex@example.com",))

    findings = scan_identity_risks()

    assert any(
        finding["finding"] == "Unused License"
        for finding in findings
    )


def test_mfa_audit_logging():

    create_employee()

    update_mfa_status(
        "alex@example.com",
        True,
        performed_by="Security Administrator",
        approved=True
    )

    log = get_workspace_audit_logs()[0]

    assert log["action"] == "Record MFA Enabled"
    assert log["performed_by"] == "Security Administrator"
    assert log["approved"] == 1
    assert log["status"] == "Simulated Success"