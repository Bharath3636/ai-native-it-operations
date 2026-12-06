import streamlit as st

from datetime import datetime, timezone
from database import get_tickets, update_ticket, add_audit_log


def render_helpdesk():

    st.header("IT Helpdesk Queue")

    tickets = get_tickets()

    open_tickets = [
        t for t in tickets
        if t["status"] != "Resolved"
    ]

    resolved_tickets = [
        t for t in tickets
        if t["status"] == "Resolved"
    ]

    overdue_tickets = [
        t for t in open_tickets
        if datetime.fromisoformat(t["sla_deadline"])
        < datetime.now(timezone.utc)
    ]

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Tickets", len(tickets))
    col2.metric("Active Tickets", len(open_tickets))
    col3.metric("Resolved", len(resolved_tickets))
    col4.metric("SLA Breaches", len(overdue_tickets))

    if not tickets:
        st.info("No tickets have been submitted.")
        return

    status_filter = st.selectbox(
        "Filter by Status",
        [
            "All",
            "Open",
            "In Progress",
            "Pending Approval",
            "Resolved",
            "Escalated"
        ]
    )

    filtered = tickets

    if status_filter != "All":
        filtered = [
            t for t in tickets
            if t["status"] == status_filter
        ]

    st.dataframe(
        filtered,
        use_container_width=True,
        hide_index=True
    )

    if not filtered:
        st.info("No tickets match the selected filter.")
        return

    st.subheader("Manage Ticket")

    ticket_map = {
        f"IT-{t['id']:04d} | {t['employee']} | {t['category']}": t
        for t in filtered
    }

    selected = st.selectbox(
        "Select Ticket",
        list(ticket_map.keys())
    )

    ticket = ticket_map[selected]

    st.write("**Description:**", ticket["description"])
    st.write("**Recommended Action:**", ticket["recommendation"])
    st.write("**Priority:**", ticket["priority"])
    st.write("**SLA Deadline (UTC):**", ticket["sla_deadline"])

    statuses = [
        "Open",
        "In Progress",
        "Pending Approval",
        "Resolved",
        "Escalated"
    ]

    new_status = st.selectbox(
        "Update Status",
        statuses,
        index=statuses.index(ticket["status"]),
        key=f"status_{ticket['id']}"
    )

    assigned_to = st.text_input(
        "Assigned Engineer",
        value=ticket["assigned_to"],
        key=f"engineer_{ticket['id']}"
    )

    if st.button("Update Ticket"):

        update_ticket(
            ticket["id"],
            new_status,
            assigned_to
        )

        add_audit_log(
            ticket["id"],
            f"Ticket updated to {new_status}",
            assigned_to,
            False,
            "Updated"
        )

        st.success("Ticket updated successfully.")
        st.rerun()