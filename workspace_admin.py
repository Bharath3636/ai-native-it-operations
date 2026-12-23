from database import get_connection, current_time


DEPARTMENT_GROUPS = {
    "Engineering": "engineering@example.com",
    "Sales": "sales@example.com",
    "People & Operations": "people@example.com",
    "IT": "it@example.com"
}

SUPPORTED_OFFICES = ["San Carlos", "Shenzhen"]


def initialize_workspace_database():

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS workspace_users (
                email TEXT PRIMARY KEY,
                full_name TEXT NOT NULL,
                department TEXT NOT NULL,
                office TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Active',
                mfa_enabled INTEGER NOT NULL DEFAULT 0,
                license_assigned INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS workspace_audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL,
                action TEXT NOT NULL,
                performed_by TEXT NOT NULL,
                approved INTEGER NOT NULL,
                status TEXT NOT NULL,
                timestamp TEXT NOT NULL
            )
        """)


def record_workspace_event(
    conn, email, action, performed_by, approved, status
):

    conn.execute("""
        INSERT INTO workspace_audit_logs (
            email,
            action,
            performed_by,
            approved,
            status,
            timestamp
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        email,
        action,
        performed_by,
        int(approved),
        status,
        current_time()
    ))


def provision_user(
    email,
    full_name,
    department,
    office,
    performed_by="IT Administrator",
    approved=False
):

    email = email.strip().lower()
    full_name = full_name.strip()

    if not email.endswith("@example.com") or email.count("@") != 1:
        raise ValueError("Use a fictional example.com email address.")

    if not email.split("@")[0] or any(c.isspace() for c in email):
        raise ValueError("Invalid email address.")

    if not full_name:
        raise ValueError("Full name is required.")

    if department not in DEPARTMENT_GROUPS:
        raise ValueError("Invalid department.")

    if office not in SUPPORTED_OFFICES:
        raise ValueError("Invalid office location.")

    with get_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        if not approved:

            record_workspace_event(
                conn, email, "Provision User",
                performed_by, False, "Blocked"
            )

            return {
                "status": "Blocked",
                "message": "Human approval is required."
            }

        existing_user = conn.execute("""
            SELECT * FROM workspace_users
            WHERE email = ?
        """, (email,)).fetchone()

        if existing_user:

            record_workspace_event(
                conn, email, "Provision User",
                performed_by, True, "Skipped"
            )

            return {
                "status": "Skipped",
                "message": "User already exists. Review existing account."
            }

        timestamp = current_time()

        conn.execute("""
            INSERT INTO workspace_users (
                email,
                full_name,
                department,
                office,
                status,
                mfa_enabled,
                license_assigned,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, 'Active', 0, 1, ?, ?)
        """, (
            email,
            full_name,
            department,
            office,
            timestamp,
            timestamp
        ))

        record_workspace_event(
            conn, email, "Provision User",
            performed_by, True, "Simulated Success"
        )

        return {
            "status": "Simulated Success",
            "message": f"Workspace user {email} provisioned."
        }


def get_workspace_users():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT * FROM workspace_users
            ORDER BY email
        """).fetchall()

        return [dict(row) for row in rows]


def get_workspace_audit_logs():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT * FROM workspace_audit_logs
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]


if __name__ == "__main__":

    initialize_workspace_database()

    print("Google Workspace Administration Engine: Online")
    print("User Management: Enabled")
    print("Multi-Office Support: Enabled")
    print("Human Approval Guardrail: Enabled")
    print("Audit Logging: Enabled")
    print("Environment: Simulation")