import pytest
import database

from workspace_admin import provision_user

from workspace_offboarding import (
    initialize_offboarding_database,
    offboard_workspace_user
)

from endpoint_management import (
    enroll_device,
    get_managed_devices,
    get_endpoint_audit_logs
)

from endpoint_security import (
    initialize_endpoint_security_database,
    update_device_compliance,
    scan_endpoint_risks,
    get_endpoint_compliance_summary
)


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_NAME",
        tmp_path / "test_endpoint_security.db"
    )

    initialize_offboarding_database()
    initialize_endpoint_security_database()


def create_device(
    device_id="DEV001",
    operating_system="macOS",
    office="San Carlos"
):

    email = f"{device_id.lower()}@example.com"

    provision_user(
        email,
        "Test Employee",
        "Engineering",
        office,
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


def test_successful_compliance_update():

    create_device()

    result = update_device_compliance(
        "DEV001",
        True,
        True,
        True,
        approved=True
    )

    assert result["status"] == "Simulated Success"

    device = get_managed_devices()[0]

    assert device["encryption_enabled"] == 1
    assert device["edr_enabled"] == 1
    assert device["patch_compliant"] == 1


def test_unauthorized_compliance_update():

    create_device()

    result = update_device_compliance(
        "DEV001",
        True,
        True,
        True,
        approved=False
    )

    assert result["status"] == "Blocked"

    device = get_managed_devices()[0]

    assert device["encryption_enabled"] == 0
    assert device["edr_enabled"] == 0
    assert device["patch_compliant"] == 0


def test_duplicate_compliance_update():

    create_device()

    update_device_compliance(
        "DEV001", True, True, True,
        approved=True
    )

    result = update_device_compliance(
        "DEV001", True, True, True,
        approved=True
    )

    assert result["status"] == "Skipped"


def test_unknown_device():

    result = update_device_compliance(
        "UNKNOWN", True, True, True,
        approved=True
    )

    assert result["status"] == "Failed"


def test_invalid_compliance_values():

    create_device()

    with pytest.raises(ValueError):

        update_device_compliance(
            "DEV001",
            "Enabled",
            True,
            True,
            approved=True
        )


def test_filevault_risk_detection():

    create_device(operating_system="macOS")

    findings = scan_endpoint_risks()

    assert any(
        finding["finding"] == "FileVault Compliance Missing"
        and finding["severity"] == "High"
        for finding in findings
    )


def test_bitlocker_risk_detection():

    create_device(operating_system="Windows")

    findings = scan_endpoint_risks()

    assert any(
        finding["finding"] == "BitLocker Compliance Missing"
        and finding["severity"] == "High"
        for finding in findings
    )


def test_edr_risk_detection():

    create_device()

    findings = scan_endpoint_risks()

    assert any(
        finding["finding"] == "EDR Protection Not Verified"
        and finding["severity"] == "High"
        for finding in findings
    )


def test_patch_risk_detection():

    create_device()

    findings = scan_endpoint_risks()

    assert any(
        finding["finding"] == "Patch Compliance Missing"
        and finding["severity"] == "Medium"
        for finding in findings
    )


def test_fully_compliant_device():

    create_device()

    update_device_compliance(
        "DEV001", True, True, True,
        approved=True
    )

    assert scan_endpoint_risks() == []


def test_terminated_employee_device():

    create_device()

    offboard_workspace_user(
        "dev001@example.com",
        approved=True
    )

    findings = scan_endpoint_risks()

    assert any(
        finding["finding"] == "Terminated Employee Device"
        and finding["severity"] == "Critical"
        for finding in findings
    )


def test_critical_risks_prioritized():

    create_device()

    offboard_workspace_user(
        "dev001@example.com",
        approved=True
    )

    findings = scan_endpoint_risks()

    assert findings[0]["severity"] == "Critical"


def test_empty_fleet_summary():

    summary = get_endpoint_compliance_summary()

    assert summary["total_enrolled_devices"] == 0
    assert summary["overall_compliance_percentage"] is None
    assert summary["encryption_compliance_percentage"] is None


def test_full_fleet_compliance():

    create_device()

    update_device_compliance(
        "DEV001", True, True, True,
        approved=True
    )

    summary = get_endpoint_compliance_summary()

    assert summary["fully_compliant_devices"] == 1
    assert summary["noncompliant_devices"] == 0
    assert summary["overall_compliance_percentage"] == 100.0


def test_partial_fleet_compliance():

    create_device("DEV001")
    create_device("DEV002", "Windows")

    update_device_compliance(
        "DEV001", True, True, True,
        approved=True
    )

    summary = get_endpoint_compliance_summary()

    assert summary["total_enrolled_devices"] == 2
    assert summary["fully_compliant_devices"] == 1
    assert summary["noncompliant_devices"] == 1
    assert summary["overall_compliance_percentage"] == 50.0
    assert summary["encryption_compliance_percentage"] == 50.0
    assert summary["edr_compliance_percentage"] == 50.0
    assert summary["patch_compliance_percentage"] == 50.0


def test_terminated_device_not_fully_compliant():

    create_device()

    update_device_compliance(
        "DEV001", True, True, True,
        approved=True
    )

    offboard_workspace_user(
        "dev001@example.com",
        approved=True
    )

    summary = get_endpoint_compliance_summary()

    assert summary["terminated_employee_devices"] == 1
    assert summary["fully_compliant_devices"] == 0
    assert summary["overall_compliance_percentage"] == 0.0


def test_multi_office_security_findings():

    create_device(
        device_id="DEV001",
        office="Shenzhen"
    )

    findings = scan_endpoint_risks()

    assert len(findings) == 3

    assert all(
        finding["office"] == "Shenzhen"
        for finding in findings
    )


def test_compliance_audit_logging():

    create_device()

    update_device_compliance(
        "DEV001",
        True,
        True,
        True,
        performed_by="Security Administrator",
        approved=True
    )

    log = get_endpoint_audit_logs()[0]

    assert log["device_id"] == "DEV001"
    assert log["action"] == "Update Device Compliance"
    assert log["performed_by"] == "Security Administrator"
    assert log["approved"] == 1
    assert log["status"] == "Simulated Success"