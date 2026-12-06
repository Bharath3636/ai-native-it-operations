import streamlit as st

from database import (
    get_tickets,
    update_ticket,
    add_audit_log
)

from sla_engine import (
    get_sla_status,
    escalate_overdue_tickets
)

from remediation import execute_remediation


def render_helpdesk():

    st.header("IT Helpdesk Queue")

    escalated = escalate_overdue_tickets()

    if escalated:
        st.warning(
            f"{len(escalated)} overdue ticket(s) "
            "automatically escalated."
        )

    tickets = get_tickets()

    for ticket in tickets:
        ticket["sla_status"] = get_sla_status(ticket)

    active = [
        t for t in tickets
        if t["status"] != "Resolved"
    ]

    resolved = [
        t for t in tickets
        if t["status"] == "Resolved"
    ]

    breached = [
        t for t in tickets
        if t["sla_status"] == "Breached"
    ]

    at_risk = [
        t for t in tickets
        if t["sla_status"] == "At Risk"
    ]

    col1, col2, col3, col4, col5 = st.columns(5)

    col1.metric("Total Tickets", len(tickets))
    col2.metric("Active Tickets", len(active))
    col3.metric("Resolved", len(resolved))
    col4.metric("SLA Breaches", len(breached))
    col5.metric("At Risk", len(at_risk))

    st.caption(
        "SLA monitoring runs whenever "
        "the helpdesk dashboard refreshes."
    )

    if st.button("Refresh SLA Monitoring"):
        st.rerun()

    if not tickets:
        st.info("No tickets have been submitted.")
        return

    st.divider()

    statuses = [
        "Open",
        "In Progress",
        "Pending Approval",
        "Resolved",
        "Escalated"
    ]

    col1, col2 = st.columns(2)

    status_filter = col1.selectbox(
        "Filter by Status",
        ["All"] + statuses
    )

    priority_filter = col2.selectbox(
        "Filter by Priority",
        [
            "All",
            "Critical",
            "High",
            "Medium",
            "Low",
            "Needs Review"
        ]
    )

    filtered = tickets

    if status_filter != "All":
        filtered = [
            t for t in filtered
            if t["status"] == status_filter
        ]

    if priority_filter != "All":
        filtered = [
            t for t in filtered
            if t["priority"] == priority_filter
        ]

    if not filtered:
        st.info("No tickets match the selected filters.")
        return

    st.dataframe(
        filtered,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    st.subheader("Manage Ticket")

    ticket_map = {
        f"IT-{t['id']:04d} | "
        f"{t['employee']} | "
        f"{t['category']}": t
        for t in filtered
    }

    selected = st.selectbox(
        "Select Ticket",
        list(ticket_map.keys())
    )

    ticket = ticket_map[selected]

    col1, col2, col3 = st.columns(3)

    col1.metric("Priority", ticket["priority"])
    col2.metric("Status", ticket["status"])
    col3.metric("SLA Status", ticket["sla_status"])

    st.write("**Description:**", ticket["description"])

    st.info(ticket["recommendation"])

    st.write(
        "**SLA Deadline (UTC):**",
        ticket["sla_deadline"]
    )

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

        st.rerun()

    st.divider()

    st.subheader("Approval-Controlled Remediation")

    st.warning(
        "All remediation actions are simulated."
    )

    if ticket["status"] == "Resolved":

        st.info("This ticket has already been resolved.")
        return

    approved = st.checkbox(
        "Approve simulated remediation",
        key=f"approval_{ticket['id']}"
    )

    if st.button(
        "Execute Remediation",
        key=f"remediation_{ticket['id']}"
    ):

        result = execute_remediation(
            ticket["category"],
            approved
        )

        add_audit_log(
            ticket["id"],
            result["message"],
            assigned_to,
            approved,
            result["status"]
        )

        if result["status"] == "Simulated Success":

            st.success(result["message"])

            st.info(
                "Verify the outcome before "
                "manually resolving the ticket."
            )

        elif result["status"] == "Blocked":

            st.error(result["message"])

        else:

            st.warning(result["message"])