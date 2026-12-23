import pytest
import sqlite3
import database

from datetime import datetime, timezone, timedelta

from workspace_admin import provision_user

from workspace_offboarding import (
    initialize_offboarding_database,
    offboard_workspace_user
)

from license_optimization import (
    initialize_license_database,
    assign_license,
    record_application_usage,
    get_license_inventory,
    scan_license_optimization,
    reclaim_license,
    get_license_audit_logs,
    get_license_summary,
    get_spending_breakdown
)


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_NAME",
        tmp_path / "test_licenses.db"
    )

    initialize_offboarding_database()
    initialize_license_database()


def create_employee(
    email="employee@example.com",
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


def create_license(
    email="employee@example.com",
    application="Slack"
):

    return assign_license(
        email,
        application,
        approved=True
    )


def age_license(
    email="employee@example.com",
    application="Slack",
    days=45
):

    timestamp = (
        datetime.now(timezone.utc)
        - timedelta(days=days)
    ).isoformat()

    with database.get_connection() as conn:

        conn.execute("""
            UPDATE software_licenses
            SET assigned_at = ?,
                last_used_at = NULL
            WHERE employee_email = ?
            AND application = ?
        """, (
            timestamp,
            email,
            application
        ))


def test_license_assignment():

    create_employee()

    result = create_license()

    assert result["status"] == "Simulated Success"

    inventory = get_license_inventory()

    assert len(inventory) == 1
    assert inventory[0]["application"] == "Slack"
    assert inventory[0]["status"] == "Assigned"
    assert inventory[0]["monthly_cost_cents"] == 1500


def test_unauthorized_assignment():

    create_employee()

    result = assign_license(
        "employee@example.com",
        "Slack",
        approved=False
    )

    assert result["status"] == "Blocked"
    assert get_license_inventory() == []


def test_duplicate_assignment():

    create_employee()
    create_license()

    result = create_license()

    assert result["status"] == "Skipped"
    assert len(get_license_inventory()) == 1


def test_unsupported_application():

    create_employee()

    with pytest.raises(ValueError):

        create_license(application="Unknown Application")


def test_unknown_employee():

    result = create_license()

    assert result["status"] == "Failed"


def test_suspended_employee_assignment():

    create_employee()

    offboard_workspace_user(
        "employee@example.com",
        approved=True
    )

    result = create_license()

    assert result["status"] == "Failed"


def test_application_usage_recording():

    create_employee()
    create_license()

    result = record_application_usage(
        "employee@example.com",
        "Slack"
    )

    assert result["status"] == "Simulated Success"
    assert get_license_inventory()[0]["last_used_at"] is not None


def test_usage_without_license():

    create_employee()

    result = record_application_usage(
        "employee@example.com",
        "Slack"
    )

    assert result["status"] == "Failed"


def test_future_usage_rejected():

    create_employee()
    create_license()

    future = (
        datetime.now(timezone.utc)
        + timedelta(days=1)
    ).isoformat()

    with pytest.raises(ValueError):

        record_application_usage(
            "employee@example.com",
            "Slack",
            future
        )


def test_usage_requires_timezone():

    create_employee()
    create_license()

    with pytest.raises(ValueError):

        record_application_usage(
            "employee@example.com",
            "Slack",
            "2026-01-01T10:00:00"
        )


def test_usage_before_assignment_rejected():

    create_employee()
    create_license()

    old_timestamp = (
        datetime.now(timezone.utc)
        - timedelta(days=1)
    ).isoformat()

    with pytest.raises(ValueError):

        record_application_usage(
            "employee@example.com",
            "Slack",
            old_timestamp
        )


def test_duplicate_usage_record():

    create_employee()
    create_license()

    timestamp = datetime.now(timezone.utc).isoformat()

    record_application_usage(
        "employee@example.com",
        "Slack",
        timestamp
    )

    result = record_application_usage(
        "employee@example.com",
        "Slack",
        timestamp
    )

    assert result["status"] == "Skipped"


def test_inactive_license_detection():

    create_employee()
    create_license()
    age_license()

    findings = scan_license_optimization()

    assert len(findings) == 1
    assert findings[0]["finding"] == "Inactive License"
    assert findings[0]["severity"] == "Medium"
    assert findings[0]["potential_monthly_savings_cents"] == 1500


def test_recently_assigned_license_not_flagged():

    create_employee()
    create_license()

    assert scan_license_optimization() == []


def test_recent_usage_prevents_inactivity_flag():

    create_employee()
    create_license()
    age_license()

    record_application_usage(
        "employee@example.com",
        "Slack"
    )

    assert scan_license_optimization() == []


def test_suspended_employee_license_detection():

    create_employee()
    create_license()

    offboard_workspace_user(
        "employee@example.com",
        approved=True
    )

    findings = scan_license_optimization()

    assert len(findings) == 1
    assert findings[0]["finding"] == "Suspended Employee License"
    assert findings[0]["severity"] == "High"


def test_successful_license_reclamation():

    create_employee()
    create_license()
    age_license()

    result = reclaim_license(
        "employee@example.com",
        "Slack",
        approved=True
    )

    assert result["status"] == "Simulated Success"
    assert result["monthly_savings_cents"] == 1500
    assert result["annual_savings_cents"] == 18000

    assert get_license_inventory()[0]["status"] == "Reclaimed"


def test_unauthorized_reclamation():

    create_employee()
    create_license()
    age_license()

    result = reclaim_license(
        "employee@example.com",
        "Slack",
        approved=False
    )

    assert result["status"] == "Blocked"
    assert get_license_inventory()[0]["status"] == "Assigned"


def test_active_license_reclamation_blocked():

    create_employee()
    create_license()

    result = reclaim_license(
        "employee@example.com",
        "Slack",
        approved=True
    )

    assert result["status"] == "Blocked"
    assert get_license_inventory()[0]["status"] == "Assigned"


def test_duplicate_reclamation():

    create_employee()
    create_license()
    age_license()

    reclaim_license(
        "employee@example.com",
        "Slack",
        approved=True
    )

    result = reclaim_license(
        "employee@example.com",
        "Slack",
        approved=True
    )

    assert result["status"] == "Skipped"
    assert result["monthly_savings_cents"] == 0


def test_license_reassignment():

    create_employee()
    create_license()
    age_license()

    reclaim_license(
        "employee@example.com",
        "Slack",
        approved=True
    )

    result = create_license()

    assert result["status"] == "Simulated Success"

    inventory = get_license_inventory()

    assert len(inventory) == 1
    assert inventory[0]["status"] == "Assigned"
    assert inventory[0]["reclaimed_at"] is None
    assert inventory[0]["last_used_at"] is None


def test_financial_summary():

    create_employee()

    create_license(application="Slack")
    create_license(application="Google Workspace")

    age_license(application="Slack")

    summary = get_license_summary()

    assert summary["assigned_licenses"] == 2
    assert summary["monthly_expenditure_usd"] == 37.0
    assert summary["annual_expenditure_usd"] == 444.0
    assert summary["potential_monthly_savings_usd"] == 15.0
    assert summary["potential_annual_savings_usd"] == 180.0

    reclaim_license(
        "employee@example.com",
        "Slack",
        approved=True
    )

    summary = get_license_summary()

    assert summary["assigned_licenses"] == 1
    assert summary["reclaimed_licenses"] == 1
    assert summary["monthly_expenditure_usd"] == 22.0
    assert summary["reclaimed_annual_value_usd"] == 180.0


def test_department_and_office_spending():

    create_employee(
        "engineer@example.com",
        "Engineering",
        "San Carlos"
    )

    create_employee(
        "sales@example.com",
        "Sales",
        "Shenzhen"
    )

    create_license(
        "engineer@example.com",
        "GitHub"
    )

    create_license(
        "sales@example.com",
        "Slack"
    )

    report = get_spending_breakdown()

    assert report["by_department"]["Engineering"] == 19.0
    assert report["by_department"]["Sales"] == 15.0

    assert report["by_office"]["San Carlos"] == 19.0
    assert report["by_office"]["Shenzhen"] == 15.0

    assert report["by_application"]["GitHub"] == 19.0
    assert report["by_application"]["Slack"] == 15.0


def test_reclamation_audit_evidence():

    create_employee()
    create_license()
    age_license()

    reclaim_license(
        "employee@example.com",
        "Slack",
        performed_by="IT Administrator",
        approved=True
    )

    log = get_license_audit_logs()[0]

    assert log["action"] == "Reclaim License"
    assert log["performed_by"] == "IT Administrator"
    assert log["approved"] == 1
    assert log["status"] == "Simulated Success"
    assert log["savings_cents"] == 1500


def test_reclamation_transaction_rollback():

    create_employee()
    create_license()
    age_license()

    with database.get_connection() as conn:

        conn.execute("""
            CREATE TRIGGER simulate_license_audit_failure
            BEFORE INSERT ON license_audit_logs
            WHEN NEW.action = 'Reclaim License'
            BEGIN
                SELECT RAISE(ABORT, 'Simulated failure');
            END
        """)

    with pytest.raises(sqlite3.IntegrityError):

        reclaim_license(
            "employee@example.com",
            "Slack",
            approved=True
        )

    assert get_license_inventory()[0]["status"] == "Assigned"

    assert not any(
        log["action"] == "Reclaim License"
        for log in get_license_audit_logs()
    )