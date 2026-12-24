import pytest

import database

from license_reconciliation import (
    initialize_license_reconciliation,
    get_workspace_license_discrepancies,
    get_saas_account_discrepancies,
    generate_license_reconciliation,
    get_reconciliation_summary
)

from workspace_admin import provision_user

from workspace_offboarding import (
    initialize_offboarding_database,
    offboard_workspace_user
)

from license_optimization import assign_license

from saas_automation import manage_account


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_NAME",
        tmp_path / "test_reconciliation.db"
    )

    initialize_license_reconciliation()
    initialize_offboarding_database()

    with database.get_connection() as conn:

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS saas_accounts (
                employee TEXT NOT NULL,
                application TEXT NOT NULL,
                status TEXT NOT NULL,
                PRIMARY KEY(employee, application)
            )
            """
        )


@pytest.fixture
def sample_employee():

    provision_user(
        "alice@example.com",
        "Alice Example",
        "IT",
        "San Carlos",
        approved=True
    )


def create_saas_record(
    application="Slack",
    status="Active"
):

    with database.get_connection() as conn:

        conn.execute(
            """
            INSERT INTO saas_accounts (
                employee,
                application,
                status
            )
            VALUES (?, ?, ?)
            """,
            (
                "alice@example.com",
                application,
                status
            )
        )


def test_empty_environment():

    assert generate_license_reconciliation() == []


def test_missing_workspace_inventory(sample_employee):

    findings = get_workspace_license_discrepancies()

    assert len(findings) == 1

    assert findings[0]["finding"] == (
        "Workspace License Missing From Inventory"
    )


def test_reconciled_workspace_license(sample_employee):

    assign_license(
        "alice@example.com",
        "Google Workspace",
        approved=True
    )

    assert get_workspace_license_discrepancies() == []


def test_workspace_mismatch_after_termination(sample_employee):

    assign_license(
        "alice@example.com",
        "Google Workspace",
        approved=True
    )

    offboard_workspace_user(
        "alice@example.com",
        approved=True
    )

    findings = get_workspace_license_discrepancies()

    assert len(findings) == 1
    assert findings[0]["severity"] == "High"


def test_active_account_missing_license(sample_employee):

    create_saas_record()

    findings = get_saas_account_discrepancies()

    assert len(findings) == 1

    assert findings[0]["finding"] == (
        "Active Account Missing License Record"
    )


def test_reconciled_saas_account(sample_employee):

    create_saas_record()

    assign_license(
        "alice@example.com",
        "Slack",
        approved=True
    )

    assert get_saas_account_discrepancies() == []


def test_inactive_account_assigned_license(sample_employee):

    create_saas_record(status="Deactivated")

    assign_license(
        "alice@example.com",
        "Slack",
        approved=True
    )

    findings = get_saas_account_discrepancies()

    assert findings[0]["finding"] == (
        "Inactive Account With Assigned License"
    )


def test_terminated_employee_active_account(sample_employee):

    create_saas_record()

    offboard_workspace_user(
        "alice@example.com",
        approved=True
    )

    findings = get_saas_account_discrepancies()

    assert findings[0]["severity"] == "Critical"


def test_workspace_not_counted_twice(sample_employee):

    create_saas_record(
        application="Google Workspace"
    )

    findings = generate_license_reconciliation()

    assert len(findings) == 1


def test_financial_source():

    summary = get_reconciliation_summary()

    assert summary["financial_source"] == (
        "Software License Inventory"
    )


def test_no_duplicate_financial_cost(sample_employee):

    create_saas_record()

    assign_license(
        "alice@example.com",
        "Slack",
        approved=True
    )

    summary = get_reconciliation_summary()

    assert summary["monthly_expenditure_usd"] == 15


def test_human_review_required(sample_employee):

    findings = generate_license_reconciliation()

    assert all(
        item["human_review_required"]
        for item in findings
    )


def test_advisory_only():

    summary = get_reconciliation_summary()

    assert summary["execution_mode"] == "Advisory Only"


def test_reconciliation_read_only(sample_employee):

    before = generate_license_reconciliation()

    get_reconciliation_summary()

    after = generate_license_reconciliation()

    assert before == after