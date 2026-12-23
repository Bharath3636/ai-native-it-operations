from database import get_connection, current_time

from workspace_admin import (
    DEPARTMENT_GROUPS,
    initialize_workspace_database,
    record_workspace_event
)


DEPARTMENT_DRIVES = {
    "Engineering": "Engineering Resources",
    "Sales": "Sales Resources",
    "People & Operations": "People Operations",
    "IT": "IT Operations"
}


def initialize_access_database():

    initialize_workspace_database()

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS workspace_group_memberships (
                email TEXT NOT NULL,
                group_email TEXT NOT NULL,
                assigned_at TEXT NOT NULL,
                PRIMARY KEY (email, group_email),
                FOREIGN KEY (email)
                    REFERENCES workspace_users(email)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS workspace_drive_permissions (
                email TEXT NOT NULL,
                drive_name TEXT NOT NULL,
                role TEXT NOT NULL,
                assigned_at TEXT NOT NULL,
                PRIMARY KEY (email, drive_name),
                FOREIGN KEY (email)
                    REFERENCES workspace_users(email)
            )
        """)


def assign_department_access(
    email,
    performed_by="IT Administrator",
    approved=False
):

    email = email.strip().lower()

    with get_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        if not approved:

            record_workspace_event(
                conn,
                email,
                "Assign Department Access",
                performed_by,
                False,
                "Blocked"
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
                conn,
                email,
                "Assign Department Access",
                performed_by,
                True,
                "Failed"
            )

            return {
                "status": "Failed",
                "message": "Active Workspace user required."
            }

        department = user["department"]
        timestamp = current_time()

        groups = [
            DEPARTMENT_GROUPS[department],
            "everyone@example.com"
        ]

        drives = [
            (DEPARTMENT_DRIVES[department], "Contributor"),
            ("Company Resources", "Viewer")
        ]

        for group_email in groups:

            conn.execute("""
                INSERT INTO workspace_group_memberships (
                    email,
                    group_email,
                    assigned_at
                )
                VALUES (?, ?, ?)
                ON CONFLICT(email, group_email)
                DO NOTHING
            """, (
                email,
                group_email,
                timestamp
            ))

        for drive_name, role in drives:

            conn.execute("""
                INSERT INTO workspace_drive_permissions (
                    email,
                    drive_name,
                    role,
                    assigned_at
                )
                VALUES (?, ?, ?, ?)
                ON CONFLICT(email, drive_name)
                DO NOTHING
            """, (
                email,
                drive_name,
                role,
                timestamp
            ))

        record_workspace_event(
            conn,
            email,
            "Assign Department Access",
            performed_by,
            True,
            "Simulated Success"
        )

        return {
            "status": "Simulated Success",
            "groups": groups,
            "drives": drives
        }


def get_group_memberships():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT *
            FROM workspace_group_memberships
            ORDER BY email, group_email
        """).fetchall()

        return [dict(row) for row in rows]


def get_drive_permissions():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT *
            FROM workspace_drive_permissions
            ORDER BY email, drive_name
        """).fetchall()

        return [dict(row) for row in rows]


if __name__ == "__main__":

    initialize_access_database()

    print("Workspace Access Management: Online")
    print("Google Groups: Enabled")
    print("Shared Drive Permissions: Enabled")
    print("Department-Based Access: Enabled")
    print("Least Privilege Policy: Configured")
    print("Human Approval Guardrail: Enabled")
    print("Environment: Simulation")