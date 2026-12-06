import sqlite3
from pathlib import Path
from datetime import datetime, timedelta, timezone

DB_NAME = Path(__file__).resolve().parent / "it_operations.db"


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def current_time():
    return datetime.now(timezone.utc).isoformat()


def initialize_database():

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee TEXT NOT NULL,
                description TEXT NOT NULL,
                category TEXT NOT NULL,
                priority TEXT NOT NULL,
                recommendation TEXT NOT NULL,
                status TEXT DEFAULT 'Open',
                assigned_to TEXT DEFAULT 'Unassigned',
                created_at TEXT NOT NULL,
                sla_deadline TEXT NOT NULL,
                resolved_at TEXT
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id INTEGER NOT NULL,
                action TEXT NOT NULL,
                performed_by TEXT NOT NULL,
                approved INTEGER NOT NULL,
                status TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                FOREIGN KEY (ticket_id) REFERENCES tickets(id)
            )
        """)


def create_ticket(
    employee,
    description,
    category,
    priority,
    recommendation
):

    sla_hours = {
        "Critical": 1,
        "High": 4,
        "Medium": 8,
        "Low": 24,
        "Needs Review": 4
    }

    created_at = datetime.now(timezone.utc)

    deadline = created_at + timedelta(
        hours=sla_hours.get(priority, 24)
    )

    with get_connection() as conn:

        cursor = conn.execute("""
            INSERT INTO tickets (
                employee,
                description,
                category,
                priority,
                recommendation,
                created_at,
                sla_deadline
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            employee,
            description,
            category,
            priority,
            recommendation,
            created_at.isoformat(),
            deadline.isoformat()
        ))

        return cursor.lastrowid


def get_tickets():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT * FROM tickets
            ORDER BY created_at DESC
        """).fetchall()

        return [dict(row) for row in rows]


def update_ticket(ticket_id, status, assigned_to):

    valid_statuses = [
        "Open",
        "In Progress",
        "Pending Approval",
        "Resolved",
        "Escalated"
    ]

    if status not in valid_statuses:
        raise ValueError("Invalid ticket status")

    resolved_at = (
        current_time()
        if status == "Resolved"
        else None
    )

    with get_connection() as conn:

        conn.execute("""
            UPDATE tickets
            SET status = ?,
                assigned_to = ?,
                resolved_at = ?
            WHERE id = ?
        """, (
            status,
            assigned_to,
            resolved_at,
            ticket_id
        ))


def add_audit_log(
    ticket_id,
    action,
    performed_by,
    approved,
    status
):

    with get_connection() as conn:

        conn.execute("""
            INSERT INTO audit_logs (
                ticket_id,
                action,
                performed_by,
                approved,
                status,
                timestamp
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            ticket_id,
            action,
            performed_by,
            int(approved),
            status,
            current_time()
        ))


def get_audit_logs():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT * FROM audit_logs
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]


if __name__ == "__main__":

    initialize_database()

    print("Database initialized successfully.")
    print("Ticket storage: Online")
    print("Audit logging: Online")
    print("SLA storage: Online")