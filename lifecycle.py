from database import get_connection, current_time

from saas_automation import (
    SUPPORTED_APPLICATIONS,
    initialize_saas_database,
    manage_account
)


DEPARTMENT_ACCESS = {
    "Engineering": [
        "Google Workspace",
        "Slack",
        "Notion",
        "Okta"
    ],
    "Sales": [
        "Google Workspace",
        "Slack",
        "Zoom",
        "Okta"
    ],
    "People & Operations": [
        "Google Workspace",
        "Slack",
        "Zoom",
        "Notion",
        "Okta"
    ],
    "IT": SUPPORTED_APPLICATIONS.copy()
}


def initialize_lifecycle_database():

    initialize_saas_database()

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS lifecycle_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee TEXT NOT NULL,
                department TEXT NOT NULL,
                workflow TEXT NOT NULL,
                approved INTEGER NOT NULL,
                status TEXT NOT NULL,
                timestamp TEXT NOT NULL
            )
        """)


def execute_lifecycle(
    employee,
    department,
    workflow,
    approved=False
):

    employee = employee.strip().lower()

    if not employee:
        raise ValueError("Employee identifier is required.")

    if department not in DEPARTMENT_ACCESS:
        raise ValueError("Invalid department.")

    if workflow not in ["Onboarding", "Offboarding"]:
        raise ValueError("Invalid lifecycle workflow.")

    if workflow == "Onboarding":

        applications = DEPARTMENT_ACCESS[department]
        action = "Provision"

        checklist = [
            "Prepare employee laptop",
            "Assign hardware asset",
            "Configure endpoint management",
            "Provide security orientation",
            "Verify application access"
        ]

    else:

        applications = SUPPORTED_APPLICATIONS
        action = "Deprovision"

        checklist = [
            "Recover employee laptop",
            "Revoke active sessions",
            "Review shared resource ownership",
            "Recover company peripherals",
            "Verify access removal"
        ]

    results = []

    for application in applications:

        result = manage_account(
            employee,
            application,
            action,
            approved
        )

        results.append({
            "Application": application,
            "Action": action,
            "Status": result["status"],
            "Details": result["message"]
        })

    if not approved:
        status = "Blocked"

    elif all(
        result["Status"] in [
            "Simulated Success",
            "Skipped"
        ]
        for result in results
    ):
        status = "Completed"

    else:
        status = "Requires Review"

    with get_connection() as conn:

        conn.execute("""
            INSERT INTO lifecycle_logs (
                employee,
                department,
                workflow,
                approved,
                status,
                timestamp
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            employee,
            department,
            workflow,
            int(approved),
            status,
            current_time()
        ))

    return {
        "employee": employee,
        "department": department,
        "workflow": workflow,
        "status": status,
        "results": results,
        "checklist": checklist
    }


def get_lifecycle_logs():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT * FROM lifecycle_logs
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]


if __name__ == "__main__":

    initialize_lifecycle_database()

    print("Employee Lifecycle Engine: Online")
    print("Department-Based Access: Enabled")
    print("Onboarding: Enabled")
    print("Offboarding: Enabled")
    print("Human Approval: Enabled")
    print("Workflow Logging: Enabled")