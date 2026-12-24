import pytest

import database

from asset_accountability import (
    initialize_asset_accountability,
    get_outstanding_terminated_assets,
    get_asset_accountability_summary
)

from workspace_admin import provision_user

from workspace_offboarding import (
    initialize_offboarding_database,
    offboard_workspace_user
)

from endpoint_management import enroll_device

from endpoint_actions import (
    initialize_endpoint_actions_database,
    execute_endpoint_action
)


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_NAME",
        tmp_path / "test_assets.db"
    )

    initialize_asset_accountability()
    initialize_offboarding_database()
    initialize_endpoint_actions_database()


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


@pytest.fixture
def terminated_device(sample_device):

    offboard_workspace_user(
        "alice@example.com",
        approved=True
    )


def test_empty_inventory():

    assert get_outstanding_terminated_assets() == []


def test_active_employee_excluded(sample_device):

    assert get_outstanding_terminated_assets() == []


def test_terminated_employee_detected(terminated_device):

    findings = get_outstanding_terminated_assets()

    assert len(findings) == 1
    assert findings[0]["device_id"] == "DEV001"


def test_enrolled_asset_is_critical(terminated_device):

    findings = get_outstanding_terminated_assets()

    assert findings[0]["severity"] == "Critical"


def test_locked_asset_remains_visible(terminated_device):

    execute_endpoint_action(
        "DEV001",
        "Remote Lock",
        "Employee termination",
        approved=True
    )

    findings = get_outstanding_terminated_assets()

    assert len(findings) == 1
    assert findings[0]["status"] == "Locked"
    assert findings[0]["severity"] == "High"


def test_wiped_asset_remains_visible(terminated_device):

    execute_endpoint_action(
        "DEV001",
        "Remote Wipe",
        "Approved offboarding",
        approved=True,
        confirmation="WIPE DEV001"
    )

    findings = get_outstanding_terminated_assets()

    assert len(findings) == 1
    assert findings[0]["status"] == "Wiped"


def test_recovered_asset_excluded(terminated_device):

    execute_endpoint_action(
        "DEV001",
        "Recover Device",
        "Physical asset returned",
        approved=True
    )

    assert get_outstanding_terminated_assets() == []


def test_recovery_required(terminated_device):

    findings = get_outstanding_terminated_assets()

    assert findings[0]["physical_recovery_required"] is True


def test_human_review_required(terminated_device):

    findings = get_outstanding_terminated_assets()

    assert findings[0]["human_review_required"] is True


def test_summary_outstanding_assets(terminated_device):

    summary = get_asset_accountability_summary()

    assert summary["outstanding_assets"] == 1
    assert summary["enrolled_assets"] == 1
    assert summary["critical_assets"] == 1


def test_summary_locked_assets(terminated_device):

    execute_endpoint_action(
        "DEV001",
        "Remote Lock",
        "Security containment",
        approved=True
    )

    summary = get_asset_accountability_summary()

    assert summary["locked_assets"] == 1
    assert summary["outstanding_assets"] == 1
    assert summary["high_priority_assets"] == 1


def test_summary_recovered_assets(terminated_device):

    execute_endpoint_action(
        "DEV001",
        "Recover Device",
        "Asset returned",
        approved=True
    )

    summary = get_asset_accountability_summary()

    assert summary["outstanding_assets"] == 0
    assert summary["recorded_recovered_assets"] == 1