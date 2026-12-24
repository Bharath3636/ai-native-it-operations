import pytest
import sqlite3
import database

from workspace_admin import provision_user

from endpoint_management import (
    enroll_device,
    get_managed_devices,
    get_endpoint_audit_logs
)

from endpoint_security import update_device_compliance

from endpoint_actions import (
    initialize_endpoint_actions_database,
    execute_endpoint_action,
    get_endpoint_action_logs,
    get_device_action_summary
)


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_NAME",
        tmp_path / "test_endpoint_actions.db"
    )

    initialize_endpoint_actions_database()


def create_device(
    device_id="DEV001",
    operating_system="macOS"
):

    email = f"{device_id.lower()}@example.com"

    provision_user(
        email,
        "Test Employee",
        "Engineering",
        "San Carlos",
        approved=True
    )

    return enroll_device(
        device_id=device_id,
        serial_number=f"SN-{device_id}",
        hostname=f"HOST-{device_id}",
        employee_email=email,
        operating_system=operating_system,
        approved=True
    )


def perform_action(
    action,
    device_id="DEV001",
    approved=True,
    confirmation="",
    reason="Security incident response",
    performed_by="IT Administrator"
):

    return execute_endpoint_action(
        device_id=device_id,
        action=action,
        reason=reason,
        performed_by=performed_by,
        approved=approved,
        confirmation=confirmation
    )


def test_remote_lock():

    create_device()

    result = perform_action("Remote Lock")

    assert result["status"] == "Simulated Success"
    assert result["new_status"] == "Locked"
    assert get_managed_devices()[0]["status"] == "Locked"


def test_remote_wipe():

    create_device()

    result = perform_action(
        "Remote Wipe",
        confirmation="WIPE DEV001"
    )

    assert result["status"] == "Simulated Success"
    assert get_managed_devices()[0]["status"] == "Wiped"


def test_wipe_requires_confirmation():

    create_device()

    result = perform_action("Remote Wipe")

    assert result["status"] == "Blocked"
    assert get_managed_devices()[0]["status"] == "Enrolled"


def test_incorrect_wipe_confirmation():

    create_device()

    result = perform_action(
        "Remote Wipe",
        confirmation="WIPE DEV002"
    )

    assert result["status"] == "Blocked"
    assert get_managed_devices()[0]["status"] == "Enrolled"


def test_unauthorized_remote_lock():

    create_device()

    result = perform_action(
        "Remote Lock",
        approved=False
    )

    assert result["status"] == "Blocked"
    assert get_managed_devices()[0]["status"] == "Enrolled"


def test_unauthorized_remote_wipe():

    create_device()

    result = perform_action(
        "Remote Wipe",
        approved=False,
        confirmation="WIPE DEV001"
    )

    assert result["status"] == "Blocked"
    assert get_managed_devices()[0]["status"] == "Enrolled"


def test_unknown_device():

    result = perform_action(
        "Remote Lock",
        device_id="UNKNOWN"
    )

    assert result["status"] == "Failed"


def test_unsupported_action():

    create_device()

    with pytest.raises(ValueError):

        perform_action("Unknown Action")


def test_reason_required():

    create_device()

    with pytest.raises(ValueError):

        perform_action(
            "Remote Lock",
            reason=""
        )


def test_duplicate_remote_lock():

    create_device()

    perform_action("Remote Lock")

    result = perform_action("Remote Lock")

    assert result["status"] == "Skipped"
    assert len(get_endpoint_action_logs()) == 1


def test_duplicate_remote_wipe():

    create_device()

    perform_action(
        "Remote Wipe",
        confirmation="WIPE DEV001"
    )

    result = perform_action(
        "Remote Wipe",
        confirmation="WIPE DEV001"
    )

    assert result["status"] == "Skipped"
    assert len(get_endpoint_action_logs()) == 1


def test_lock_then_wipe():

    create_device()

    perform_action("Remote Lock")

    result = perform_action(
        "Remote Wipe",
        confirmation="WIPE DEV001"
    )

    assert result["status"] == "Simulated Success"
    assert result["previous_status"] == "Locked"
    assert result["new_status"] == "Wiped"


def test_device_recovery():

    create_device()

    result = perform_action("Recover Device")

    assert result["status"] == "Simulated Success"
    assert get_managed_devices()[0]["status"] == "Recovered"


def test_wiped_device_recovery():

    create_device()

    perform_action(
        "Remote Wipe",
        confirmation="WIPE DEV001"
    )

    result = perform_action("Recover Device")

    assert result["status"] == "Simulated Success"
    assert get_managed_devices()[0]["status"] == "Recovered"


def test_invalid_state_transition():

    create_device()

    perform_action("Recover Device")

    result = perform_action("Remote Lock")

    assert result["status"] == "Failed"
    assert get_managed_devices()[0]["status"] == "Recovered"


def test_wipe_resets_compliance():

    create_device()

    update_device_compliance(
        "DEV001",
        True,
        True,
        True,
        approved=True
    )

    perform_action(
        "Remote Wipe",
        confirmation="WIPE DEV001"
    )

    device = get_managed_devices()[0]

    assert device["encryption_enabled"] == 0
    assert device["edr_enabled"] == 0
    assert device["patch_compliant"] == 0


def test_endpoint_action_evidence():

    create_device()

    perform_action(
        "Remote Lock",
        performed_by="Security Administrator",
        reason="Lost corporate laptop"
    )

    log = get_endpoint_action_logs()[0]

    assert log["device_id"] == "DEV001"
    assert log["action"] == "Remote Lock"
    assert log["previous_status"] == "Enrolled"
    assert log["new_status"] == "Locked"
    assert log["reason"] == "Lost corporate laptop"
    assert log["performed_by"] == "Security Administrator"


def test_blocked_action_audit():

    create_device()

    perform_action(
        "Remote Wipe",
        approved=False
    )

    log = get_endpoint_audit_logs()[0]

    assert log["action"] == "Remote Wipe"
    assert log["status"] == "Blocked"
    assert log["approved"] == 0
    assert get_endpoint_action_logs() == []


def test_device_action_summary():

    create_device("DEV001")
    create_device("DEV002", "Windows")
    create_device("DEV003")
    create_device("DEV004", "Windows")

    perform_action(
        "Remote Lock",
        device_id="DEV002"
    )

    perform_action(
        "Remote Wipe",
        device_id="DEV003",
        confirmation="WIPE DEV003"
    )

    perform_action(
        "Recover Device",
        device_id="DEV004"
    )

    summary = get_device_action_summary()

    assert summary["total_devices"] == 4
    assert summary["enrolled_devices"] == 1
    assert summary["locked_devices"] == 1
    assert summary["wiped_devices"] == 1
    assert summary["recovered_devices"] == 1


def test_transaction_rollback():

    create_device()

    with database.get_connection() as conn:

        conn.execute("""
            CREATE TRIGGER simulate_action_failure
            BEFORE INSERT ON endpoint_action_logs
            BEGIN
                SELECT RAISE(ABORT, 'Simulated failure');
            END
        """)

    with pytest.raises(sqlite3.IntegrityError):

        perform_action("Remote Lock")

    assert get_managed_devices()[0]["status"] == "Enrolled"
    assert get_endpoint_action_logs() == []

    assert not any(
        log["action"] == "Remote Lock"
        for log in get_endpoint_audit_logs()
    )