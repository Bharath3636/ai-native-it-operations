import pytest
import database

from workspace_admin import provision_user

from workspace_offboarding import (
    initialize_offboarding_database,
    offboard_workspace_user
)

from endpoint_management import (
    initialize_endpoint_database,
    enroll_device,
    get_managed_devices,
    get_endpoint_audit_logs,
    get_endpoint_summary
)


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_NAME",
        tmp_path / "test_endpoints.db"
    )

    initialize_offboarding_database()
    initialize_endpoint_database()


def create_employee(
    email="alex@example.com",
    office="San Carlos"
):

    return provision_user(
        email,
        "Test Employee",
        "Engineering",
        office,
        approved=True
    )


def create_device(
    device_id="DEV001",
    serial_number="SN001",
    hostname="MAC001",
    employee_email="alex@example.com",
    operating_system="macOS",
    approved=True,
    performed_by="IT Administrator"
):

    return enroll_device(
        device_id=device_id,
        serial_number=serial_number,
        hostname=hostname,
        employee_email=employee_email,
        operating_system=operating_system,
        performed_by=performed_by,
        approved=approved
    )


def test_macos_jamf_enrollment():

    create_employee()

    result = create_device()

    assert result["status"] == "Simulated Success"
    assert result["mdm_platform"] == "Jamf"
    assert result["operating_system"] == "macOS"


def test_windows_intune_enrollment():

    create_employee()

    result = create_device(
        operating_system="Windows",
        hostname="WIN001"
    )

    assert result["status"] == "Simulated Success"
    assert result["mdm_platform"] == "Intune"


def test_enrollment_requires_approval():

    create_employee()

    result = create_device(approved=False)

    assert result["status"] == "Blocked"
    assert get_managed_devices() == []


def test_unknown_employee():

    result = create_device()

    assert result["status"] == "Failed"
    assert get_managed_devices() == []


def test_suspended_employee_enrollment_blocked():

    create_employee()

    offboard_workspace_user(
        "alex@example.com",
        approved=True
    )

    result = create_device()

    assert result["status"] == "Failed"
    assert get_managed_devices() == []


def test_duplicate_device_enrollment():

    create_employee()

    create_device()

    result = create_device()

    assert result["status"] == "Skipped"
    assert len(get_managed_devices()) == 1


def test_conflicting_device_id():

    create_employee()

    create_device()

    result = create_device(
        serial_number="SN002"
    )

    assert result["status"] == "Failed"
    assert len(get_managed_devices()) == 1


def test_duplicate_serial_number():

    create_employee()

    create_device()

    result = create_device(
        device_id="DEV002",
        hostname="MAC002"
    )

    assert result["status"] == "Failed"
    assert len(get_managed_devices()) == 1


def test_duplicate_hostname():

    create_employee()

    create_device()

    result = create_device(
        device_id="DEV002",
        serial_number="SN002"
    )

    assert result["status"] == "Failed"
    assert len(get_managed_devices()) == 1


def test_unsupported_operating_system():

    create_employee()

    with pytest.raises(ValueError):

        create_device(
            operating_system="UnknownOS"
        )


def test_missing_device_identifier():

    create_employee()

    with pytest.raises(ValueError):

        create_device(device_id="")


def test_employee_device_mapping():

    create_employee()

    create_device()

    device = get_managed_devices()[0]

    assert device["employee_email"] == "alex@example.com"
    assert device["status"] == "Enrolled"


def test_default_security_status():

    create_employee()

    create_device()

    device = get_managed_devices()[0]

    assert device["encryption_enabled"] == 0
    assert device["edr_enabled"] == 0
    assert device["patch_compliant"] == 0


def test_shenzhen_device_enrollment():

    create_employee(office="Shenzhen")

    result = create_device()

    assert result["office"] == "Shenzhen"
    assert get_managed_devices()[0]["office"] == "Shenzhen"


def test_endpoint_audit_logging():

    create_employee()

    create_device(
        performed_by="Endpoint Administrator"
    )

    log = get_endpoint_audit_logs()[0]

    assert log["device_id"] == "DEV001"
    assert log["action"] == "Enroll Device"
    assert log["performed_by"] == "Endpoint Administrator"
    assert log["approved"] == 1
    assert log["status"] == "Simulated Success"


def test_endpoint_inventory_summary():

    create_employee(
        email="alex@example.com",
        office="San Carlos"
    )

    create_employee(
        email="sam@example.com",
        office="Shenzhen"
    )

    create_device()

    create_device(
        device_id="DEV002",
        serial_number="SN002",
        hostname="WIN002",
        employee_email="sam@example.com",
        operating_system="Windows"
    )

    summary = get_endpoint_summary()

    assert summary["total_devices"] == 2
    assert summary["macos_devices"] == 1
    assert summary["windows_devices"] == 1
    assert summary["jamf_devices"] == 1
    assert summary["intune_devices"] == 1
    assert summary["san_carlos_devices"] == 1
    assert summary["shenzhen_devices"] == 1
    assert summary["enrolled_devices"] == 2