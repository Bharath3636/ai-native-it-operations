import csv
import json

import pytest

import database
import compliance_reporting as compliance

from workspace_admin import provision_user
from workspace_access import assign_department_access
from workspace_security import update_mfa_status
from workspace_offboarding import offboard_workspace_user

from endpoint_management import enroll_device
from endpoint_security import update_device_compliance
from endpoint_actions import execute_endpoint_action

from license_optimization import assign_license


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_NAME",
        tmp_path / "test_compliance.db"
    )

    compliance.initialize_compliance_reporting()


@pytest.fixture
def sample_environment():

    provision_user(
        "alice@example.com",
        "Alice Example",
        "IT",
        "San Carlos",
        approved=True
    )

    assign_department_access(
        "alice@example.com",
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

    assign_license(
        "alice@example.com",
        "Slack",
        approved=True
    )


def get_control(control_id):

    return next(
        control
        for control in compliance.generate_control_assessment()
        if control["control_id"] == control_id
    )


# 1. Correct number of controls

def test_control_count():

    controls = compliance.generate_control_assessment()

    assert len(controls) == 7


# 2. Unique control identifiers

def test_unique_control_ids():

    controls = compliance.generate_control_assessment()

    identifiers = [
        control["control_id"]
        for control in controls
    ]

    assert len(identifiers) == len(set(identifiers))


# 3. Empty environment is not assessed

def test_empty_environment():

    controls = compliance.generate_control_assessment()

    assert all(
        control["status"] == "Not Assessed"
        for control in controls
    )


# 4. No false compliance percentage

def test_empty_compliance_percentage():

    summary = compliance.get_compliance_summary()

    assert summary["control_pass_percentage"] is None


# 5. Fully compliant control

def test_passing_control():

    result = compliance.evaluate_control(
        "TEST-001",
        "Example Control",
        10,
        10,
        "Test Evidence"
    )

    assert result["status"] == "Pass"
    assert result["compliance_percentage"] == 100


# 6. Partially compliant control

def test_partial_compliance():

    result = compliance.evaluate_control(
        "TEST-001",
        "Example Control",
        8,
        10,
        "Test Evidence"
    )

    assert result["status"] == "Needs Review"
    assert result["compliance_percentage"] == 80
    assert result["noncompliant_records"] == 2


# 7. Missing MFA detected

def test_missing_mfa(sample_environment):

    control = get_control("IAM-001")

    assert control["status"] == "Needs Review"
    assert control["noncompliant_records"] == 1


# 8. MFA compliance verified

def test_enabled_mfa(sample_environment):

    update_mfa_status(
        "alice@example.com",
        True,
        approved=True
    )

    control = get_control("IAM-001")

    assert control["status"] == "Pass"


# 9. Workspace license removed after offboarding

def test_offboarding_license_control(sample_environment):

    offboard_workspace_user(
        "alice@example.com",
        approved=True
    )

    control = get_control("IAM-002")

    assert control["status"] == "Pass"


# 10. Missing encryption detected

def test_missing_encryption(sample_environment):

    control = get_control("END-001")

    assert control["status"] == "Needs Review"


# 11. Encryption compliance verified

def test_encryption_compliance(sample_environment):

    update_device_compliance(
        "DEV001",
        True,
        False,
        False,
        approved=True
    )

    control = get_control("END-001")

    assert control["status"] == "Pass"


# 12. EDR compliance verified

def test_edr_compliance(sample_environment):

    update_device_compliance(
        "DEV001",
        False,
        True,
        False,
        approved=True
    )

    control = get_control("END-002")

    assert control["status"] == "Pass"


# 13. Patch compliance verified

def test_patch_compliance(sample_environment):

    update_device_compliance(
        "DEV001",
        False,
        False,
        True,
        approved=True
    )

    control = get_control("END-003")

    assert control["status"] == "Pass"


# 14. Active employee device ownership

def test_active_device_ownership(sample_environment):

    control = get_control("END-004")

    assert control["status"] == "Pass"


# 15. Terminated employee device detected

def test_terminated_device_ownership(sample_environment):

    offboard_workspace_user(
        "alice@example.com",
        approved=True
    )

    control = get_control("END-004")

    assert control["status"] == "Needs Review"


# 16. Active employee SaaS license

def test_valid_saas_license(sample_environment):

    control = get_control("SAA-001")

    assert control["status"] == "Pass"


# 17. Suspended employee SaaS license

def test_suspended_employee_license(sample_environment):

    offboard_workspace_user(
        "alice@example.com",
        approved=True
    )

    control = get_control("SAA-001")

    assert control["status"] == "Needs Review"


# 18. Summary calculations

def test_summary_calculation(sample_environment):

    summary = compliance.get_compliance_summary()

    assert summary["total_controls"] == 7

    assert (
        summary["passed_controls"]
        + summary["controls_needing_review"]
        + summary["not_assessed_controls"]
        == 7
    )


# 19. Evidence classification

def test_evidence_classification():

    evidence = compliance.collect_compliance_evidence()

    assert evidence["classification"] == "Internal - Restricted"
    assert evidence["environment"] == "Simulation"


# 20. No certification claim

def test_no_certification_claim():

    evidence = compliance.collect_compliance_evidence()

    assert evidence["certification_claim"] is False
    assert len(evidence["limitations"]) > 0


# 21. Evidence contains operational records

def test_operational_evidence(sample_environment):

    evidence = compliance.collect_compliance_evidence()

    assert len(evidence["workspace_users"]) == 1
    assert len(evidence["managed_devices"]) == 1
    assert len(evidence["software_licenses"]) == 1
    assert len(evidence["group_memberships"]) > 0
    assert len(evidence["drive_permissions"]) > 0


# 22. Administrative action evidence

def test_endpoint_action_evidence(sample_environment):

    execute_endpoint_action(
        "DEV001",
        "Remote Lock",
        "Security review",
        approved=True
    )

    evidence = compliance.collect_compliance_evidence()

    assert len(evidence["endpoint_actions"]) == 1


# 23. JSON evidence export

def test_json_export(tmp_path, sample_environment):

    output = compliance.export_json_evidence(
        tmp_path / "reports"
    )

    assert output.exists()

    with output.open(encoding="utf-8") as file:

        evidence = json.load(file)

    assert evidence["environment"] == "Simulation"
    assert len(evidence["control_assessment"]) == 7


# 24. CSV assessment export

def test_csv_export(tmp_path):

    output = compliance.export_control_assessment_csv(
        tmp_path / "reports"
    )

    assert output.exists()

    with output.open(
        newline="",
        encoding="utf-8"
    ) as file:

        records = list(csv.DictReader(file))

    assert len(records) == 7
    assert "control_id" in records[0]
    assert "status" in records[0]


# 25. CSV formula injection protection

def test_csv_formula_protection():

    for value in [
        "=1+1",
        "+1+1",
        "-1+1",
        "@SUM(A1:A2)",
        "  =1+1"
    ]:

        assert compliance.sanitize_csv_value(
            value
        ).startswith("'")

    assert compliance.sanitize_csv_value(
        "Normal text"
    ) == "Normal text"

    assert compliance.sanitize_csv_value(100) == 100