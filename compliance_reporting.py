import csv
import json

from pathlib import Path

from database import current_time

from workspace_admin import (
    get_workspace_users,
    get_workspace_audit_logs
)

from workspace_access import (
    get_group_memberships,
    get_drive_permissions
)

from workspace_offboarding import (
    initialize_offboarding_database,
    get_offboarding_logs
)

from workspace_security import (
    get_security_summary
)

from endpoint_management import (
    get_managed_devices,
    get_endpoint_audit_logs
)

from endpoint_security import (
    get_endpoint_compliance_summary
)

from endpoint_actions import (
    initialize_endpoint_actions_database,
    get_endpoint_action_logs
)

from license_optimization import (
    initialize_license_database,
    get_license_inventory,
    get_license_audit_logs,
    get_license_summary
)

from operations_advisor import (
    generate_operations_recommendations
)


def initialize_compliance_reporting():

    initialize_offboarding_database()
    initialize_endpoint_actions_database()
    initialize_license_database()


def evaluate_control(
    control_id,
    name,
    compliant,
    total,
    evidence_source
):

    if total == 0:

        status = "Not Assessed"
        percentage = None

    else:

        percentage = round(
            compliant / total * 100,
            2
        )

        status = (
            "Pass"
            if compliant == total
            else "Needs Review"
        )

    return {
        "control_id": control_id,
        "control_name": name,
        "status": status,
        "compliant_records": compliant,
        "total_records": total,
        "noncompliant_records": total - compliant,
        "compliance_percentage": percentage,
        "evidence_source": evidence_source
    }


def generate_control_assessment():

    identity = get_security_summary()

    endpoint = get_endpoint_compliance_summary()

    users = get_workspace_users()

    licenses = get_license_inventory()

    suspended_users = [
        user for user in users
        if user["status"] == "Suspended"
    ]

    suspended_without_license = sum(
        1 for user in suspended_users
        if not user["license_assigned"]
    )

    assigned_licenses = [
        license_record
        for license_record in licenses
        if license_record["status"] == "Assigned"
    ]

    valid_licenses = sum(
        1 for license_record in assigned_licenses
        if license_record["employee_status"] == "Active"
    )

    enrolled_devices = endpoint[
        "total_enrolled_devices"
    ]

    return [

        evaluate_control(
            "IAM-001",
            "Active User MFA Compliance",
            identity["mfa_enabled_users"],
            identity["active_users"],
            "Google Workspace Identity Inventory"
        ),

        evaluate_control(
            "IAM-002",
            "Suspended Account License Removal",
            suspended_without_license,
            len(suspended_users),
            "Google Workspace User Inventory"
        ),

        evaluate_control(
            "END-001",
            "Endpoint Encryption Compliance",
            endpoint["encrypted_devices"],
            enrolled_devices,
            "Jamf and Intune Device Inventory"
        ),

        evaluate_control(
            "END-002",
            "Endpoint Detection and Response",
            endpoint["edr_protected_devices"],
            enrolled_devices,
            "Endpoint Security Inventory"
        ),

        evaluate_control(
            "END-003",
            "Endpoint Patch Compliance",
            endpoint["patch_compliant_devices"],
            enrolled_devices,
            "Endpoint Security Inventory"
        ),

        evaluate_control(
            "END-004",
            "Enrolled Device Ownership Compliance",
            enrolled_devices
            - endpoint["terminated_employee_devices"],
            enrolled_devices,
            "Endpoint and Identity Inventory"
        ),

        evaluate_control(
            "SAA-001",
            "Active Employee License Assignment",
            valid_licenses,
            len(assigned_licenses),
            "SaaS License Inventory"
        )
    ]


def get_compliance_summary(controls=None):

    if controls is None:

        controls = generate_control_assessment()

    passed = sum(
        1 for control in controls
        if control["status"] == "Pass"
    )

    needs_review = sum(
        1 for control in controls
        if control["status"] == "Needs Review"
    )

    not_assessed = sum(
        1 for control in controls
        if control["status"] == "Not Assessed"
    )

    assessed = passed + needs_review

    return {
        "total_controls": len(controls),
        "passed_controls": passed,
        "controls_needing_review": needs_review,
        "not_assessed_controls": not_assessed,
        "assessed_controls": assessed,
        "control_pass_percentage": (
            round(passed / assessed * 100, 2)
            if assessed else None
        ),
        "environment": "Simulation",
        "assessment_type": "Internal Control Review"
    }


def collect_compliance_evidence():

    controls = generate_control_assessment()

    return {
        "report_name": (
            "Corporate IT Compliance Evidence"
        ),
        "generated_at": current_time(),
        "environment": "Simulation",
        "classification": "Internal - Restricted",
        "certification_claim": False,

        "summary": get_compliance_summary(controls),

        "control_assessment": controls,

        "identity_security_summary": (
            get_security_summary()
        ),

        "endpoint_security_summary": (
            get_endpoint_compliance_summary()
        ),

        "license_summary": get_license_summary(),

        "workspace_users": get_workspace_users(),

        "group_memberships": get_group_memberships(),

        "drive_permissions": get_drive_permissions(),

        "offboarding_evidence": get_offboarding_logs(),

        "managed_devices": get_managed_devices(),

        "endpoint_actions": get_endpoint_action_logs(),

        "software_licenses": get_license_inventory(),

        "workspace_audit_logs": (
            get_workspace_audit_logs()
        ),

        "endpoint_audit_logs": (
            get_endpoint_audit_logs()
        ),

        "license_audit_logs": (
            get_license_audit_logs()
        ),

        "operational_findings": (
            generate_operations_recommendations()
        ),

        "limitations": [
            "All integrations and records are simulated.",
            "Control assessments are based on local records.",
            "Audit logs are not tamper-resistant.",
            "This report does not establish SOC 2 certification.",
            "Human review is required.",
            "Evidence contains employee and device identifiers."
        ]
    }


def export_json_evidence(output_directory="reports"):

    directory = Path(output_directory)

    directory.mkdir(
        parents=True,
        exist_ok=True
    )

    evidence = collect_compliance_evidence()

    output_file = (
        directory / "compliance_evidence.json"
    )

    with output_file.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            evidence,
            file,
            indent=2,
            ensure_ascii=False
        )

    return output_file


def sanitize_csv_value(value):

    if isinstance(value, str):

        if value.lstrip().startswith(
            ("=", "+", "-", "@")
        ):

            return "'" + value

    return value


def export_control_assessment_csv(
    output_directory="reports"
):

    directory = Path(output_directory)

    directory.mkdir(
        parents=True,
        exist_ok=True
    )

    controls = generate_control_assessment()

    output_file = (
        directory / "control_assessment.csv"
    )

    fields = [
        "control_id",
        "control_name",
        "status",
        "compliant_records",
        "total_records",
        "noncompliant_records",
        "compliance_percentage",
        "evidence_source"
    ]

    with output_file.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields
        )

        writer.writeheader()

        for control in controls:

            writer.writerow({
                key: sanitize_csv_value(value)
                for key, value in control.items()
            })

    return output_file


if __name__ == "__main__":

    initialize_compliance_reporting()

    summary = get_compliance_summary()

    print("=" * 55)
    print("CORPORATE IT COMPLIANCE REPORT")
    print("=" * 55)

    print(
        json.dumps(summary, indent=2)
    )

    print()

    for control in generate_control_assessment():

        print(
            f'{control["control_id"]} | '
            f'{control["control_name"]} | '
            f'{control["status"]}'
        )

    print()

    print(
        f"JSON evidence: {export_json_evidence()}"
    )

    print(
        f"CSV assessment: {export_control_assessment_csv()}"
    )

    print()
    print("Environment: Simulation")
    print("Human review required.")
    print("No certification claims are made.")