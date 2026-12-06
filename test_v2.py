import pytest
from datetime import datetime, timedelta, timezone

import database

from database import (
    initialize_database,
    create_ticket,
    get_tickets,
    update_ticket,
    add_audit_log,
    get_audit_logs,
    get_connection
)

from saas_automation import (
    initialize_saas_database,
    manage_account,
    get_saas_accounts,
    get_provisioning_logs
)

from lifecycle import (
    initialize_lifecycle_database,
    execute_lifecycle,
    get_lifecycle_logs
)

from sla_engine import (
    get_sla_status,
    escalate_overdue_tickets
)

from classifier import classify_incident


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_NAME",
        tmp_path / "test_operations.db"
    )

    initialize_database()
    initialize_saas_database()
    initialize_lifecycle_database()


def sample_ticket():

    return create_ticket(
        "Test Employee",
        "Unable to access Okta",
        "Identity & Access",
        "High",
        "Verify authentication settings"
    )


def test_ticket_creation():

    ticket_id = sample_ticket()

    tickets = get_tickets()

    assert len(tickets) == 1
    assert tickets[0]["id"] == ticket_id
    assert tickets[0]["status"] == "Open"


def test_ticket_assignment():

    ticket_id = sample_ticket()

    update_ticket(
        ticket_id,
        "In Progress",
        "IT Engineer"
    )

    ticket = get_tickets()[0]

    assert ticket["status"] == "In Progress"
    assert ticket["assigned_to"] == "IT Engineer"


def test_ticket_resolution():

    ticket_id = sample_ticket()

    update_ticket(
        ticket_id,
        "Resolved",
        "IT Engineer"
    )

    ticket = get_tickets()[0]

    assert ticket["status"] == "Resolved"
    assert ticket["resolved_at"] is not None


def test_invalid_ticket_status():

    ticket_id = sample_ticket()

    with pytest.raises(ValueError):

        update_ticket(
            ticket_id,
            "Invalid",
            "IT Engineer"
        )


def test_persistent_audit_log():

    ticket_id = sample_ticket()

    add_audit_log(
        ticket_id,
        "Test action",
        "IT Engineer",
        True,
        "Completed"
    )

    logs = get_audit_logs()

    assert len(logs) == 1
    assert logs[0]["approved"] == 1


def test_saas_unauthorized_provisioning():

    result = manage_account(
        "employee@example.com",
        "Slack",
        "Provision",
        False
    )

    assert result["status"] == "Blocked"
    assert len(get_saas_accounts()) == 0
    assert len(get_provisioning_logs()) == 1


def test_saas_approved_provisioning():

    result = manage_account(
        "employee@example.com",
        "Slack",
        "Provision",
        True
    )

    assert result["status"] == "Simulated Success"
    assert get_saas_accounts()[0]["status"] == "Active"


def test_duplicate_provisioning():

    manage_account(
        "employee@example.com",
        "Slack",
        "Provision",
        True
    )

    result = manage_account(
        "employee@example.com",
        "Slack",
        "Provision",
        True
    )

    assert result["status"] == "Skipped"
    assert len(get_saas_accounts()) == 1


def test_saas_deprovisioning():

    manage_account(
        "employee@example.com",
        "Slack",
        "Provision",
        True
    )

    result = manage_account(
        "employee@example.com",
        "Slack",
        "Deprovision",
        True
    )

    assert result["status"] == "Simulated Success"
    assert get_saas_accounts()[0]["status"] == "Deactivated"


def test_unsupported_application():

    result = manage_account(
        "employee@example.com",
        "Unsupported App",
        "Provision",
        True
    )

    assert result["status"] == "Failed"


def test_lifecycle_blocked():

    result = execute_lifecycle(
        "employee@example.com",
        "Engineering",
        "Onboarding",
        False
    )

    assert result["status"] == "Blocked"
    assert len(get_saas_accounts()) == 0


def test_department_based_onboarding():

    result = execute_lifecycle(
        "employee@example.com",
        "Engineering",
        "Onboarding",
        True
    )

    accounts = get_saas_accounts()

    assert result["status"] == "Completed"
    assert len(accounts) == 4
    assert all(a["status"] == "Active" for a in accounts)
    assert "Zoom" not in [a["application"] for a in accounts]


def test_complete_offboarding():

    execute_lifecycle(
        "employee@example.com",
        "Engineering",
        "Onboarding",
        True
    )

    result = execute_lifecycle(
        "employee@example.com",
        "Engineering",
        "Offboarding",
        True
    )

    assert result["status"] == "Completed"

    assert all(
        account["status"] == "Deactivated"
        for account in get_saas_accounts()
    )

    assert len(get_lifecycle_logs()) == 2


def test_ticket_within_sla():

    sample_ticket()

    ticket = get_tickets()[0]

    assert get_sla_status(ticket) == "Within SLA"


def test_sla_escalation():

    ticket_id = sample_ticket()

    deadline = (
        datetime.now(timezone.utc)
        - timedelta(hours=1)
    ).isoformat()

    with get_connection() as conn:

        conn.execute(
            "UPDATE tickets SET sla_deadline=? WHERE id=?",
            (deadline, ticket_id)
        )

    escalated = escalate_overdue_tickets()

    assert ticket_id in escalated
    assert get_tickets()[0]["status"] == "Escalated"
    assert len(get_audit_logs()) == 1


def test_duplicate_sla_escalation():

    ticket_id = sample_ticket()

    deadline = (
        datetime.now(timezone.utc)
        - timedelta(hours=1)
    ).isoformat()

    with get_connection() as conn:

        conn.execute(
            "UPDATE tickets SET sla_deadline=? WHERE id=?",
            (deadline, ticket_id)
        )

    escalate_overdue_tickets()

    assert escalate_overdue_tickets() == []
    assert len(get_audit_logs()) == 1


def test_office_technology_classification():

    result = classify_incident(
        "Conference room microphone is not working"
    )

    assert result["category"] == "Office Technology"


def test_google_workspace_classification():

    result = classify_incident(
        "Google Workspace software access request"
    )

    assert result["category"] == "SaaS Applications"