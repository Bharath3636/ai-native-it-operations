from database import get_connection, current_time


SUPPORTED_APPLICATIONS = [
    "Google Workspace",
    "Slack",
    "Zoom",
    "Notion",
    "Okta"
]


def initialize_saas_database():

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS saas_accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee TEXT NOT NULL,
                application TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(employee, application)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS provisioning_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee TEXT NOT NULL,
                application TEXT NOT NULL,
                action TEXT NOT NULL,
                approved INTEGER NOT NULL,
                status TEXT NOT NULL,
                timestamp TEXT NOT NULL
            )
        """)


def record_event(
    conn,
    employee,
    application,
    action,
    approved,
    status
):

    conn.execute("""
        INSERT INTO provisioning_logs (
            employee,
            application,
            action,
            approved,
            status,
            timestamp
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        employee,
        application,
        action,
        int(approved),
        status,
        current_time()
    ))


def manage_account(
    employee,
    application,
    action,
    approved=False
):

    employee = employee.strip().lower()

    if not employee:
        return {
            "status": "Failed",
            "message": "Employee identifier is required."
        }

    if application not in SUPPORTED_APPLICATIONS:
        return {
            "status": "Failed",
            "message": "Unsupported application."
        }

    if action not in ["Provision", "Deprovision"]:
        return {
            "status": "Failed",
            "message": "Unsupported action."
        }

    with get_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        if not approved:

            record_event(
                conn,
                employee,
                application,
                action,
                False,
                "Blocked"
            )

            return {
                "status": "Blocked",
                "message": "Human approval is required."
            }

        account = conn.execute("""
            SELECT * FROM saas_accounts
            WHERE employee = ? AND application = ?
        """, (
            employee,
            application
        )).fetchone()

        if action == "Provision":

            if account and account["status"] == "Active":

                status = "Skipped"
                message = "Account already exists and is active."

            else:

                timestamp = current_time()

                conn.execute("""
                    INSERT INTO saas_accounts (
                        employee,
                        application,
                        status,
                        created_at,
                        updated_at
                    )
                    VALUES (?, ?, 'Active', ?, ?)
                    ON CONFLICT(employee, application)
                    DO UPDATE SET
                        status = 'Active',
                        updated_at = excluded.updated_at
                """, (
                    employee,
                    application,
                    timestamp,
                    timestamp
                ))

                status = "Simulated Success"
                message = f"{application} account provisioned."

        else:

            if not account or account["status"] != "Active":

                status = "Skipped"
                message = "No active account found."

            else:

                conn.execute("""
                    UPDATE saas_accounts
                    SET status = 'Deactivated',
                        updated_at = ?
                    WHERE employee = ?
                    AND application = ?
                """, (
                    current_time(),
                    employee,
                    application
                ))

                status = "Simulated Success"
                message = f"{application} account deprovisioned."

        record_event(
            conn,
            employee,
            application,
            action,
            True,
            status
        )

        return {
            "status": status,
            "message": message
        }


def get_saas_accounts():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT * FROM saas_accounts
            ORDER BY employee, application
        """).fetchall()

        return [dict(row) for row in rows]


def get_provisioning_logs():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT * FROM provisioning_logs
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]


if __name__ == "__main__":

    initialize_saas_database()

    print("SaaS Automation Engine: Online")
    print("Account Provisioning: Enabled")
    print("Account Deprovisioning: Enabled")
    print("Human Approval Guardrail: Enabled")
    print("Duplicate Prevention: Enabled")
    print("Environment: Simulation")