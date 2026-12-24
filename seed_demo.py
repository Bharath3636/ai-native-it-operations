from datetime import datetime, timedelta, timezone

from database import get_connection
from operations_advisor import initialize_advisor
from execution_gateway import (
    initialize_execution_gateway,
    execute_approved_request
)
from scim_engine import (
    initialize_scim_database,
    process_scim_event
)
from workspace_security import update_mfa_status
from endpoint_management import enroll_device
from endpoint_security import update_device_compliance
from license_optimization import (
    assign_license,
    APPLICATION_CATALOG
)
from approval_governance import (
    create_approval_request,
    review_approval_request
)


def seed_demo():

    initialize_advisor()
    initialize_execution_gateway()
    initialize_scim_database()

    with get_connection() as conn:

        existing = conn.execute(
            "SELECT COUNT(*) FROM workspace_users"
        ).fetchone()[0]

    if existing:

        print("Existing workspace records detected.")
        print("Seeding stopped to prevent duplicate data.")
        return

    departments = [
        "Engineering",
        "Sales",
        "People & Operations",
        "IT"
    ]

    offices = ["San Carlos", "Shenzhen"]

    applications = list(APPLICATION_CATALOG)

    for i in range(1, 41):

        email = f"employee{i:03d}@example.com"
        department = departments[(i - 1) % 4]
        office = offices[(i - 1) % 2]

        process_scim_event(
            f"HIRE-{i:03d}",
            "Employee Hired",
            email,
            full_name=f"Demo Employee {i:03d}",
            department=department,
            office=office,
            approved=True
        )

        update_mfa_status(
            email,
            enabled=(i % 8 != 0),
            approved=True
        )

        device_id = f"DEV{i:03d}"

        enroll_device(
            device_id,
            f"SERIAL{i:03d}",
            f"LAPTOP{i:03d}",
            email,
            "macOS" if i % 2 else "Windows",
            approved=True
        )

        update_device_compliance(
            device_id,
            encryption_enabled=(i % 9 != 0),
            edr_enabled=(i % 11 != 0),
            patch_compliant=(i % 6 != 0),
            approved=True
        )

        for application in applications[:4]:

            assign_license(
                email,
                application,
                approved=True
            )

        if i % 3 == 0:

            for application in applications[4:]:

                assign_license(
                    email,
                    application,
                    approved=True
                )

    # Simulate licenses inactive for 45 days.

    old_date = (
        datetime.now(timezone.utc)
        - timedelta(days=45)
    ).isoformat()

    with get_connection() as conn:

        conn.execute(
            """
            UPDATE software_licenses
            SET assigned_at = ?,
                last_used_at = ?
            WHERE employee_email IN (
                'employee005@example.com',
                'employee010@example.com',
                'employee015@example.com'
            )
            AND application != 'Google Workspace'
            """,
            (old_date, old_date)
        )

    # Simulate three employee departures.

    for i in [38, 39, 40]:

        process_scim_event(
            f"TERM-{i:03d}",
            "Employee Terminated",
            f"employee{i:03d}@example.com",
            approved=True
        )

    # Approved administrative actions.

    for action, device in [
        ("Remote Lock", "DEV038"),
        ("Recover Device", "DEV039")
    ]:

        request = create_approval_request(
            action,
            device,
            "Employee offboarding",
            "admin@example.com"
        )

        request_id = request["request_id"]

        review_approval_request(
            request_id,
            "security@example.com",
            "Approve",
            "Offboarding evidence reviewed"
        )

        execute_approved_request(
            request_id,
            "operator@example.com"
        )

    # Pending administrative requests.

    create_approval_request(
        "Remote Wipe",
        "DEV040",
        "Terminated employee device",
        "admin@example.com",
        payload={
            "confirmation": "WIPE DEV040"
        }
    )

    create_approval_request(
        "Reclaim License",
        "employee038@example.com",
        "Employee termination",
        "admin@example.com",
        payload={
            "application": "Slack"
        }
    )

    create_approval_request(
        "Offboard User",
        "employee037@example.com",
        "Pending HR verification",
        "admin@example.com"
    )

    print("=" * 50)
    print("ENTERPRISE DEMO DATA CREATED")
    print("=" * 50)
    print("40 fictional employee records")
    print("40 simulated endpoints")
    print("Two office locations")
    print("SaaS optimization opportunities")
    print("Identity and endpoint security findings")
    print("Approval and execution evidence")
    print("Environment: Simulation")


if __name__ == "__main__":

    seed_demo()