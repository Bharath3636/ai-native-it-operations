from datetime import datetime, timezone
from database import get_connection, current_time


def get_sla_status(ticket):

    deadline = datetime.fromisoformat(
        ticket["sla_deadline"]
    )

    if ticket["status"] == "Resolved":

        if ticket["resolved_at"]:

            resolved = datetime.fromisoformat(
                ticket["resolved_at"]
            )

            if resolved > deadline:
                return "Resolved Late"

        return "Resolved"

    remaining = (
        deadline - datetime.now(timezone.utc)
    ).total_seconds()

    if remaining <= 0:
        return "Breached"

    if remaining <= 3600:
        return "At Risk"

    return "Within SLA"


def escalate_overdue_tickets():

    escalated = []

    with get_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        tickets = conn.execute("""
            SELECT * FROM tickets
            WHERE status NOT IN ('Resolved', 'Escalated')
        """).fetchall()

        for row in tickets:

            ticket = dict(row)

            if get_sla_status(ticket) != "Breached":
                continue

            conn.execute("""
                UPDATE tickets
                SET status = 'Escalated'
                WHERE id = ?
            """, (ticket["id"],))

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
                ticket["id"],
                "Automatic SLA breach escalation",
                "SLA Automation Engine",
                0,
                "Escalated",
                current_time()
            ))

            escalated.append(ticket["id"])

    return escalated


if __name__ == "__main__":

    print("SLA Automation Engine: Online")

    results = escalate_overdue_tickets()

    print("Escalated tickets:", results)
    print("Total escalations:", len(results))