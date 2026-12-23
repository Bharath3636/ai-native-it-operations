from database import get_connection, current_time

from workspace_admin import (
    initialize_workspace_database,
    record_workspace_event
)


def initialize_security_database():

    initialize_workspace_database()


def update_mfa_status(
    email,
    enabled,
    performed_by="IT Administrator",
    approved=False
):

    email = email.strip().lower()

    if not isinstance(enabled, bool):
        raise ValueError("MFA status must be a boolean.")

    with get_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        action = (
            "Record MFA Enabled"
            if enabled
            else "Record MFA Disabled"
        )

        if not approved:

            record_workspace_event(
                conn, email, action,
                performed_by, False, "Blocked"
            )

            return {
                "status": "Blocked",
                "message": "Human approval is required."
            }

        user = conn.execute("""
            SELECT * FROM workspace_users
            WHERE email = ?
        """, (email,)).fetchone()

        if not user or user["status"] != "Active":

            record_workspace_event(
                conn, email, action,
                performed_by, True, "Failed"
            )

            return {
                "status": "Failed",
                "message": "Active Workspace user required."
            }

        if user["mfa_enabled"] == int(enabled):

            record_workspace_event(
                conn, email, action,
                performed_by, True, "Skipped"
            )

            return {
                "status": "Skipped",
                "message": "MFA status is already up to date."
            }

        conn.execute("""
            UPDATE workspace_users
            SET mfa_enabled = ?,
                updated_at = ?
            WHERE email = ?
        """, (
            int(enabled),
            current_time(),
            email
        ))

        record_workspace_event(
            conn, email, action,
            performed_by, True, "Simulated Success"
        )

        return {
            "status": "Simulated Success",
            "email": email,
            "mfa_enabled": enabled
        }


def scan_identity_risks():

    findings = []

    with get_connection() as conn:

        users = conn.execute("""
            SELECT * FROM workspace_users
            ORDER BY email
        """).fetchall()

        for user in users:

            if (
                user["status"] == "Active"
                and not user["mfa_enabled"]
            ):

                findings.append({
                    "email": user["email"],
                    "department": user["department"],
                    "office": user["office"],
                    "severity": (
                        "Critical"
                        if user["department"] == "IT"
                        else "High"
                    ),
                    "finding": "MFA Not Enabled",
                    "recommendation": (
                        "Require MFA enrollment and "
                        "verify identity security settings."
                    )
                })

            if (
                user["status"] == "Suspended"
                and user["license_assigned"]
            ):

                findings.append({
                    "email": user["email"],
                    "department": user["department"],
                    "office": user["office"],
                    "severity": "Medium",
                    "finding": "Unused License",
                    "recommendation": (
                        "Review and reclaim the license."
                    )
                })

            if (
                user["status"] == "Active"
                and not user["license_assigned"]
            ):

                findings.append({
                    "email": user["email"],
                    "department": user["department"],
                    "office": user["office"],
                    "severity": "Medium",
                    "finding": "Missing Workspace License",
                    "recommendation": (
                        "Review employee licensing requirements."
                    )
                })

    return findings


def get_security_summary():

    with get_connection() as conn:

        users = conn.execute("""
            SELECT status, mfa_enabled, license_assigned
            FROM workspace_users
        """).fetchall()

    active = [
        user for user in users
        if user["status"] == "Active"
    ]

    protected = [
        user for user in active
        if user["mfa_enabled"]
    ]

    compliance = (
        round(len(protected) / len(active) * 100, 2)
        if active
        else None
    )

    return {
        "total_users": len(users),
        "active_users": len(active),
        "mfa_enabled_users": len(protected),
        "mfa_missing_users": len(active) - len(protected),
        "mfa_compliance_percentage": compliance,
        "suspended_users": sum(
            user["status"] == "Suspended"
            for user in users
        ),
        "assigned_licenses": sum(
            user["license_assigned"]
            for user in users
        )
    }


if __name__ == "__main__":

    initialize_security_database()

    print("Workspace Identity Security Engine: Online")
    print("MFA Compliance Monitoring: Enabled")
    print("Identity Risk Detection: Enabled")
    print("License Risk Detection: Enabled")
    print("Administrative Audit Logging: Enabled")
    print("Environment: Simulation")