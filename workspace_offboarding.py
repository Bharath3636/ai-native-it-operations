from database import get_connection, current_time

from workspace_admin import record_workspace_event

from workspace_access import initialize_access_database


def initialize_offboarding_database():

    initialize_access_database()

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS workspace_offboarding_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL,
                groups_removed INTEGER NOT NULL,
                drives_removed INTEGER NOT NULL,
                sessions_revoked INTEGER NOT NULL,
                licenses_reclaimed INTEGER NOT NULL,
                performed_by TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                FOREIGN KEY (email)
                    REFERENCES workspace_users(email)
            )
        """)


def offboard_workspace_user(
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
                "Offboard User",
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

        if not user:

            record_workspace_event(
                conn,
                email,
                "Offboard User",
                performed_by,
                True,
                "Failed"
            )

            return {
                "status": "Failed",
                "message": "Workspace user not found."
            }

        groups_removed = conn.execute("""
            DELETE FROM workspace_group_memberships
            WHERE email = ?
        """, (email,)).rowcount

        drives_removed = conn.execute("""
            DELETE FROM workspace_drive_permissions
            WHERE email = ?
        """, (email,)).rowcount

        licenses_reclaimed = int(user["license_assigned"])

        sessions_revoked = int(user["status"] == "Active")

        if (
            user["status"] == "Suspended"
            and groups_removed == 0
            and drives_removed == 0
            and licenses_reclaimed == 0
        ):

            record_workspace_event(
                conn,
                email,
                "Offboard User",
                performed_by,
                True,
                "Skipped"
            )

            return {
                "status": "Skipped",
                "message": "User already offboarded."
            }

        conn.execute("""
            UPDATE workspace_users
            SET status = 'Suspended',
                license_assigned = 0,
                updated_at = ?
            WHERE email = ?
        """, (
            current_time(),
            email
        ))

        conn.execute("""
            INSERT INTO workspace_offboarding_logs (
                email,
                groups_removed,
                drives_removed,
                sessions_revoked,
                licenses_reclaimed,
                performed_by,
                timestamp
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            email,
            groups_removed,
            drives_removed,
            sessions_revoked,
            licenses_reclaimed,
            performed_by,
            current_time()
        ))

        record_workspace_event(
            conn,
            email,
            "Offboard User",
            performed_by,
            True,
            "Simulated Success"
        )

        return {
            "status": "Simulated Success",
            "email": email,
            "account_status": "Suspended",
            "groups_removed": groups_removed,
            "drives_removed": drives_removed,
            "session_revocation_simulated": bool(sessions_revoked),
            "licenses_reclaimed": licenses_reclaimed
        }


def get_offboarding_logs():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT *
            FROM workspace_offboarding_logs
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]


if __name__ == "__main__":

    initialize_offboarding_database()

    print("Secure Workspace Offboarding Engine: Online")
    print("Account Suspension: Enabled")
    print("Google Groups Removal: Enabled")
    print("Shared Drive Revocation: Enabled")
    print("Session Revocation: Simulated")
    print("License Reclamation: Enabled")
    print("Human Approval Guardrail: Enabled")
    print("Transactional Execution: Enabled")
    print("Audit Logging: Enabled")
    print("Environment: Simulation")