from database import get_connection, current_time

from endpoint_management import (
    initialize_endpoint_database,
    record_endpoint_event
)


def initialize_endpoint_security_database():

    initialize_endpoint_database()


def update_device_compliance(
    device_id,
    encryption_enabled,
    edr_enabled,
    patch_compliant,
    performed_by="IT Administrator",
    approved=False
):

    device_id = device_id.strip().upper()

    values = [
        encryption_enabled,
        edr_enabled,
        patch_compliant
    ]

    if not all(isinstance(value, bool) for value in values):

        raise ValueError(
            "Compliance values must be boolean."
        )

    with get_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        action = "Update Device Compliance"

        if not approved:

            record_endpoint_event(
                conn,
                device_id,
                action,
                performed_by,
                False,
                "Blocked"
            )

            return {
                "status": "Blocked",
                "message": "Human approval is required."
            }

        device = conn.execute("""
            SELECT *
            FROM managed_devices
            WHERE device_id = ?
        """, (device_id,)).fetchone()

        if not device or device["status"] != "Enrolled":

            record_endpoint_event(
                conn,
                device_id,
                action,
                performed_by,
                True,
                "Failed"
            )

            return {
                "status": "Failed",
                "message": "Enrolled device required."
            }

        unchanged = (
            device["encryption_enabled"] == int(encryption_enabled)
            and device["edr_enabled"] == int(edr_enabled)
            and device["patch_compliant"] == int(patch_compliant)
        )

        if unchanged:

            record_endpoint_event(
                conn,
                device_id,
                action,
                performed_by,
                True,
                "Skipped"
            )

            return {
                "status": "Skipped",
                "message": "Compliance status already up to date."
            }

        conn.execute("""
            UPDATE managed_devices
            SET encryption_enabled = ?,
                edr_enabled = ?,
                patch_compliant = ?,
                updated_at = ?
            WHERE device_id = ?
        """, (
            int(encryption_enabled),
            int(edr_enabled),
            int(patch_compliant),
            current_time(),
            device_id
        ))

        record_endpoint_event(
            conn,
            device_id,
            action,
            performed_by,
            True,
            "Simulated Success"
        )

        return {
            "status": "Simulated Success",
            "device_id": device_id,
            "encryption_enabled": encryption_enabled,
            "edr_enabled": edr_enabled,
            "patch_compliant": patch_compliant
        }


def scan_endpoint_risks():

    findings = []

    with get_connection() as conn:

        devices = conn.execute("""
            SELECT
                d.*,
                u.status AS employee_status
            FROM managed_devices d
            JOIN workspace_users u
                ON d.employee_email = u.email
            WHERE d.status = 'Enrolled'
            ORDER BY d.device_id
        """).fetchall()

    for device in devices:

        base = {
            "device_id": device["device_id"],
            "hostname": device["hostname"],
            "employee_email": device["employee_email"],
            "office": device["office"],
            "mdm_platform": device["mdm_platform"]
        }

        if device["employee_status"] == "Suspended":

            findings.append({
                **base,
                "severity": "Critical",
                "finding": "Terminated Employee Device",
                "recommendation": (
                    "Review device ownership, initiate "
                    "containment and coordinate asset recovery."
                )
            })

        if not device["encryption_enabled"]:

            encryption_type = (
                "FileVault"
                if device["operating_system"] == "macOS"
                else "BitLocker"
            )

            findings.append({
                **base,
                "severity": "High",
                "finding": f"{encryption_type} Compliance Missing",
                "recommendation": (
                    f"Verify and enforce {encryption_type} "
                    "disk encryption through MDM."
                )
            })

        if not device["edr_enabled"]:

            findings.append({
                **base,
                "severity": "High",
                "finding": "EDR Protection Not Verified",
                "recommendation": (
                    "Verify endpoint security agent "
                    "installation and health."
                )
            })

        if not device["patch_compliant"]:

            findings.append({
                **base,
                "severity": "Medium",
                "finding": "Patch Compliance Missing",
                "recommendation": (
                    "Review outstanding security updates "
                    "and initiate approved patch deployment."
                )
            })

    severity_order = {
        "Critical": 0,
        "High": 1,
        "Medium": 2
    }

    return sorted(
        findings,
        key=lambda item: severity_order[item["severity"]]
    )


def get_endpoint_compliance_summary():

    with get_connection() as conn:

        devices = conn.execute("""
            SELECT
                d.*,
                u.status AS employee_status
            FROM managed_devices d
            JOIN workspace_users u
                ON d.employee_email = u.email
            WHERE d.status = 'Enrolled'
        """).fetchall()

    total = len(devices)

    encrypted = sum(
        device["encryption_enabled"]
        for device in devices
    )

    edr_protected = sum(
        device["edr_enabled"]
        for device in devices
    )

    patched = sum(
        device["patch_compliant"]
        for device in devices
    )

    compliant = sum(
        bool(
            device["encryption_enabled"]
            and device["edr_enabled"]
            and device["patch_compliant"]
            and device["employee_status"] == "Active"
        )
        for device in devices
    )

    terminated_employee_devices = sum(
        device["employee_status"] == "Suspended"
        for device in devices
    )

    def percentage(count):

        return round(count / total * 100, 2) if total else None

    return {
        "total_enrolled_devices": total,
        "encrypted_devices": encrypted,
        "edr_protected_devices": edr_protected,
        "patch_compliant_devices": patched,
        "fully_compliant_devices": compliant,
        "noncompliant_devices": total - compliant,
        "terminated_employee_devices": terminated_employee_devices,
        "encryption_compliance_percentage": percentage(encrypted),
        "edr_compliance_percentage": percentage(edr_protected),
        "patch_compliance_percentage": percentage(patched),
        "overall_compliance_percentage": percentage(compliant)
    }


if __name__ == "__main__":

    initialize_endpoint_security_database()

    print("Endpoint Security Compliance Engine: Online")
    print("FileVault Monitoring: Enabled")
    print("BitLocker Monitoring: Enabled")
    print("EDR Monitoring: Enabled")
    print("Patch Compliance Monitoring: Enabled")
    print("Terminated Employee Device Detection: Enabled")
    print("Risk Classification: Enabled")
    print("Compliance Reporting: Enabled")
    print("Administrative Audit Logging: Enabled")
    print("Environment: Simulation")