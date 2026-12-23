from datetime import datetime, timezone, timedelta

from database import get_connection, current_time

from workspace_admin import initialize_workspace_database


# Fictional monthly license costs in USD cents.

APPLICATION_CATALOG = {
    "Google Workspace": 2200,
    "Slack": 1500,
    "Zoom": 1600,
    "Notion": 1200,
    "Okta": 1000,
    "GitHub": 1900,
    "Figma": 1500
}

INACTIVITY_THRESHOLD_DAYS = 30


def initialize_license_database():

    initialize_workspace_database()

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS software_licenses (
                license_id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_email TEXT NOT NULL,
                application TEXT NOT NULL,
                monthly_cost_cents INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'Assigned',
                assigned_at TEXT NOT NULL,
                last_used_at TEXT,
                reclaimed_at TEXT,
                UNIQUE(employee_email, application),
                FOREIGN KEY (employee_email)
                    REFERENCES workspace_users(email)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS license_audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_email TEXT NOT NULL,
                application TEXT NOT NULL,
                action TEXT NOT NULL,
                performed_by TEXT NOT NULL,
                approved INTEGER NOT NULL,
                status TEXT NOT NULL,
                savings_cents INTEGER NOT NULL DEFAULT 0,
                timestamp TEXT NOT NULL
            )
        """)


def record_license_event(
    conn,
    email,
    application,
    action,
    performed_by,
    approved,
    status,
    savings_cents=0
):

    conn.execute("""
        INSERT INTO license_audit_logs (
            employee_email,
            application,
            action,
            performed_by,
            approved,
            status,
            savings_cents,
            timestamp
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        email,
        application,
        action,
        performed_by,
        int(approved is True),
        status,
        savings_cents,
        current_time()
    ))


def assign_license(
    email,
    application,
    performed_by="IT Administrator",
    approved=False
):

    email = email.strip().lower()

    if application not in APPLICATION_CATALOG:
        raise ValueError("Unsupported SaaS application.")

    with get_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        def respond(status, message):

            record_license_event(
                conn, email, application,
                "Assign License", performed_by,
                approved, status
            )

            return {
                "status": status,
                "message": message
            }

        if approved is not True:

            return respond(
                "Blocked",
                "Human approval is required."
            )

        employee = conn.execute("""
            SELECT *
            FROM workspace_users
            WHERE email = ?
        """, (email,)).fetchone()

        if not employee or employee["status"] != "Active":

            return respond(
                "Failed",
                "Active employee required."
            )

        existing = conn.execute("""
            SELECT *
            FROM software_licenses
            WHERE employee_email = ?
            AND application = ?
        """, (email, application)).fetchone()

        if existing and existing["status"] == "Assigned":

            return respond(
                "Skipped",
                "License already assigned."
            )

        timestamp = current_time()

        conn.execute("""
            INSERT INTO software_licenses (
                employee_email,
                application,
                monthly_cost_cents,
                status,
                assigned_at,
                last_used_at,
                reclaimed_at
            )
            VALUES (?, ?, ?, 'Assigned', ?, NULL, NULL)
            ON CONFLICT(employee_email, application)
            DO UPDATE SET
                status = 'Assigned',
                monthly_cost_cents = excluded.monthly_cost_cents,
                assigned_at = excluded.assigned_at,
                last_used_at = NULL,
                reclaimed_at = NULL
        """, (
            email,
            application,
            APPLICATION_CATALOG[application],
            timestamp
        ))

        return respond(
            "Simulated Success",
            "License assigned."
        )


def record_application_usage(
    email,
    application,
    used_at=None
):

    email = email.strip().lower()

    timestamp = (
        datetime.now(timezone.utc)
        if used_at is None
        else datetime.fromisoformat(used_at)
    )

    if timestamp.tzinfo is None:
        raise ValueError("Timestamp must include a timezone.")

    if timestamp > datetime.now(timezone.utc):
        raise ValueError("Usage cannot be in the future.")

    with get_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        license_record = conn.execute("""
            SELECT *
            FROM software_licenses
            WHERE employee_email = ?
            AND application = ?
            AND status = 'Assigned'
        """, (email, application)).fetchone()

        if not license_record:

            return {
                "status": "Failed",
                "message": "Assigned license not found."
            }

        assigned_at = datetime.fromisoformat(
            license_record["assigned_at"]
        )

        if timestamp < assigned_at:
            raise ValueError("Usage predates license assignment.")

        previous = license_record["last_used_at"]

        if previous and timestamp <= datetime.fromisoformat(previous):

            return {
                "status": "Skipped",
                "message": "Usage record is not newer."
            }

        conn.execute("""
            UPDATE software_licenses
            SET last_used_at = ?
            WHERE license_id = ?
        """, (
            timestamp.isoformat(),
            license_record["license_id"]
        ))

        return {
            "status": "Simulated Success",
            "message": "Application usage recorded."
        }


def get_license_inventory():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT
                l.*,
                u.department,
                u.office,
                u.status AS employee_status
            FROM software_licenses l
            JOIN workspace_users u
                ON l.employee_email = u.email
            ORDER BY l.application, l.employee_email
        """).fetchall()

        return [dict(row) for row in rows]


def scan_license_optimization():

    findings = []

    cutoff = datetime.now(timezone.utc) - timedelta(
        days=INACTIVITY_THRESHOLD_DAYS
    )

    for license_record in get_license_inventory():

        if license_record["status"] != "Assigned":
            continue

        last_activity = datetime.fromisoformat(
            license_record["last_used_at"]
            or license_record["assigned_at"]
        )

        if license_record["employee_status"] == "Suspended":

            reason = "Suspended Employee License"
            severity = "High"

        elif last_activity <= cutoff:

            reason = "Inactive License"
            severity = "Medium"

        else:
            continue

        monthly_cost = license_record["monthly_cost_cents"]

        findings.append({
            "employee_email": license_record["employee_email"],
            "application": license_record["application"],
            "department": license_record["department"],
            "office": license_record["office"],
            "severity": severity,
            "finding": reason,
            "potential_monthly_savings_cents": monthly_cost,
            "potential_annual_savings_cents": monthly_cost * 12
        })

    return sorted(
        findings,
        key=lambda item: (
            item["severity"] != "High",
            -item["potential_monthly_savings_cents"]
        )
    )


def reclaim_license(
    email,
    application,
    performed_by="IT Administrator",
    approved=False
):

    email = email.strip().lower()

    with get_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        def respond(status, message, savings=0):

            record_license_event(
                conn, email, application,
                "Reclaim License", performed_by,
                approved, status, savings
            )

            return {
                "status": status,
                "message": message,
                "monthly_savings_cents": savings,
                "annual_savings_cents": savings * 12
            }

        if approved is not True:

            return respond(
                "Blocked",
                "Human approval is required."
            )

        license_record = conn.execute("""
            SELECT
                l.*,
                u.status AS employee_status
            FROM software_licenses l
            JOIN workspace_users u
                ON l.employee_email = u.email
            WHERE l.employee_email = ?
            AND l.application = ?
        """, (email, application)).fetchone()

        if not license_record:

            return respond(
                "Failed",
                "License not found."
            )

        if license_record["status"] == "Reclaimed":

            return respond(
                "Skipped",
                "License already reclaimed."
            )

        cutoff = datetime.now(timezone.utc) - timedelta(
            days=INACTIVITY_THRESHOLD_DAYS
        )

        last_activity = datetime.fromisoformat(
            license_record["last_used_at"]
            or license_record["assigned_at"]
        )

        eligible = (
            license_record["employee_status"] == "Suspended"
            or last_activity <= cutoff
        )

        if not eligible:

            return respond(
                "Blocked",
                "License is not eligible for reclamation."
            )

        conn.execute("""
            UPDATE software_licenses
            SET status = 'Reclaimed',
                reclaimed_at = ?
            WHERE license_id = ?
        """, (
            current_time(),
            license_record["license_id"]
        ))

        return respond(
            "Simulated Success",
            "License reclaimed.",
            license_record["monthly_cost_cents"]
        )


def get_license_audit_logs():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT *
            FROM license_audit_logs
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]


def get_license_summary():

    inventory = get_license_inventory()

    assigned = [
        item for item in inventory
        if item["status"] == "Assigned"
    ]

    reclaimed = [
        item for item in inventory
        if item["status"] == "Reclaimed"
    ]

    monthly_cost = sum(
        item["monthly_cost_cents"]
        for item in assigned
    )

    potential_savings = sum(
        item["potential_monthly_savings_cents"]
        for item in scan_license_optimization()
    )

    reclaimed_value = sum(
        item["monthly_cost_cents"]
        for item in reclaimed
    )

    return {
        "total_license_records": len(inventory),
        "assigned_licenses": len(assigned),
        "reclaimed_licenses": len(reclaimed),
        "monthly_expenditure_usd": monthly_cost / 100,
        "annual_expenditure_usd": monthly_cost * 12 / 100,
        "potential_monthly_savings_usd": potential_savings / 100,
        "potential_annual_savings_usd": potential_savings * 12 / 100,
        "reclaimed_monthly_value_usd": reclaimed_value / 100,
        "reclaimed_annual_value_usd": reclaimed_value * 12 / 100
    }


def get_spending_breakdown():

    report = {
        "by_department": {},
        "by_office": {},
        "by_application": {}
    }

    for item in get_license_inventory():

        if item["status"] != "Assigned":
            continue

        cost = item["monthly_cost_cents"]

        for category, field in [
            ("by_department", "department"),
            ("by_office", "office"),
            ("by_application", "application")
        ]:

            key = item[field]

            report[category][key] = (
                report[category].get(key, 0) + cost
            )

    return {
        category: {
            key: cents / 100
            for key, cents in values.items()
        }
        for category, values in report.items()
    }


if __name__ == "__main__":

    initialize_license_database()

    print("SaaS License Optimization Engine: Online")
    print("Application Catalog: Enabled")
    print("License Inventory: Enabled")
    print("Usage Monitoring: Simulated")
    print("Inactive License Detection: Enabled")
    print("Suspended Employee Detection: Enabled")
    print("License Reclamation: Enabled")
    print("Cost Optimization Reporting: Enabled")
    print("Department and Office Reporting: Enabled")
    print("Administrative Audit Logging: Enabled")
    print("Environment: Simulation")