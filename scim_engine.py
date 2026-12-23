import json

from database import get_connection, current_time

from workspace_admin import (
    provision_user,
    get_workspace_users
)

from workspace_access import assign_department_access

from workspace_offboarding import (
    initialize_offboarding_database,
    offboard_workspace_user
)


SUPPORTED_EVENTS = [
    "Employee Hired",
    "Employee Terminated"
]


def initialize_scim_database():

    initialize_offboarding_database()

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS scim_events (
                event_id TEXT PRIMARY KEY,
                email TEXT NOT NULL,
                event_type TEXT NOT NULL,
                payload TEXT NOT NULL,
                approved INTEGER NOT NULL,
                status TEXT NOT NULL,
                result TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)


def save_event(
    event_id,
    email,
    event_type,
    payload,
    approved,
    status,
    result
):

    with get_connection() as conn:

        conn.execute("""
            UPDATE scim_events
            SET approved = ?,
                status = ?,
                result = ?,
                updated_at = ?
            WHERE event_id = ?
        """, (
            int(approved),
            status,
            json.dumps(result),
            current_time(),
            event_id
        ))


def process_scim_event(
    event_id,
    event_type,
    email,
    full_name="",
    department="",
    office="",
    approved=False
):

    event_id = event_id.strip()
    email = email.strip().lower()

    if not event_id:
        raise ValueError("Event ID is required.")

    if event_type not in SUPPORTED_EVENTS:
        raise ValueError("Unsupported lifecycle event.")

    if not email.endswith("@example.com"):
        raise ValueError("Use a fictional example.com email.")

    payload = {
        "email": email,
        "full_name": full_name,
        "department": department,
        "office": office
    }

    with get_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        existing = conn.execute("""
            SELECT * FROM scim_events
            WHERE event_id = ?
        """, (event_id,)).fetchone()

        if existing:

            if (
                existing["event_type"] != event_type
                or json.loads(existing["payload"]) != payload
            ):

                return {
                    "status": "Failed",
                    "message": "Event ID conflicts with existing event."
                }

            if existing["status"] == "Completed":

                return {
                    "status": "Skipped",
                    "message": "Event already processed."
                }

            if existing["status"] == "Processing":

                return {
                    "status": "Skipped",
                    "message": "Event is already processing."
                }

            if existing["status"] == "Requires Review":

                return {
                    "status": "Requires Review",
                    "message": "Manual reconciliation required."
                }

        if not approved:

            status = "Blocked"

        else:

            status = "Processing"

        timestamp = current_time()

        conn.execute("""
            INSERT INTO scim_events (
                event_id,
                email,
                event_type,
                payload,
                approved,
                status,
                result,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(event_id)
            DO UPDATE SET
                approved = excluded.approved,
                status = excluded.status,
                result = excluded.result,
                updated_at = excluded.updated_at
        """, (
            event_id,
            email,
            event_type,
            json.dumps(payload),
            int(approved),
            status,
            json.dumps({}),
            timestamp,
            timestamp
        ))

    if not approved:

        return {
            "status": "Blocked",
            "message": "Human approval is required."
        }

    results = []

    try:

        if event_type == "Employee Hired":

            provisioning = provision_user(
                email=email,
                full_name=full_name,
                department=department,
                office=office,
                performed_by="SCIM Engine",
                approved=True
            )

            results.append({
                "action": "Provision Workspace User",
                "result": provisioning
            })

            user = next(
                (
                    user for user in get_workspace_users()
                    if user["email"] == email
                ),
                None
            )

            if (
                not user
                or user["status"] != "Active"
                or user["department"] != department
                or user["office"] != office
            ):

                raise ValueError(
                    "Existing identity requires reconciliation."
                )

            access = assign_department_access(
                email,
                performed_by="SCIM Engine",
                approved=True
            )

            results.append({
                "action": "Assign Department Access",
                "result": access
            })

        else:

            offboarding = offboard_workspace_user(
                email,
                performed_by="SCIM Engine",
                approved=True
            )

            results.append({
                "action": "Offboard Workspace User",
                "result": offboarding
            })

        successful = all(
            item["result"]["status"] in [
                "Simulated Success",
                "Skipped"
            ]
            for item in results
        )

        status = (
            "Completed"
            if successful
            else "Requires Review"
        )

    except Exception as error:

        status = "Requires Review"

        results.append({
            "action": "Workflow Error",
            "result": {
                "status": "Failed",
                "message": str(error)
            }
        })

    response = {
        "event_id": event_id,
        "email": email,
        "event_type": event_type,
        "status": status,
        "results": results
    }

    save_event(
        event_id,
        email,
        event_type,
        payload,
        approved,
        status,
        response
    )

    return response


def get_scim_events():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT *
            FROM scim_events
            ORDER BY created_at DESC
        """).fetchall()

        return [dict(row) for row in rows]


if __name__ == "__main__":

    initialize_scim_database()

    print("SCIM Identity Lifecycle Engine: Online")
    print("HR Event Processing: Enabled")
    print("Automated Onboarding: Enabled")
    print("Automated Offboarding: Enabled")
    print("Duplicate Event Prevention: Enabled")
    print("Human Approval Guardrail: Enabled")
    print("Lifecycle Audit Evidence: Enabled")
    print("Environment: Simulation")