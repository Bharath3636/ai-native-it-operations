import streamlit as st

from database import (
    initialize_database,
    get_tickets,
    get_audit_logs
)

from employee_portal import render_employee_portal
from helpdesk import render_helpdesk
from saas_dashboard import render_saas_dashboard
from lifecycle_dashboard import render_lifecycle_dashboard


st.set_page_config(
    page_title="Intelligent IT Operations",
    page_icon="⚙️",
    layout="wide"
)

initialize_database()

st.sidebar.title("Intelligent IT Operations")
st.sidebar.caption("Version 2.0 | IT Service Delivery")

st.sidebar.divider()

page = st.sidebar.radio(
    "Navigation",
    [
         "Operations Overview",
   	 "Employee Portal",
   	 "IT Helpdesk",
   	 "SaaS Administration",
   	 "Employee Lifecycle",
  	  "Audit Logs"
    ]
)

st.sidebar.divider()

st.sidebar.success("Classification Engine: Online")
st.sidebar.success("SQLite Database: Online")
st.sidebar.success("Ticket Management: Online")
st.sidebar.info("Environment: Simulation")


if page == "Operations Overview":

    st.title("Intelligent IT Operations")

    st.caption(
        "IT Service Delivery | Workflow Automation | "
        "Operational Intelligence"
    )

    tickets = get_tickets()
    logs = get_audit_logs()

    active = [
        t for t in tickets
        if t["status"] != "Resolved"
    ]

    resolved = [
        t for t in tickets
        if t["status"] == "Resolved"
    ]

    escalated = [
        t for t in tickets
        if t["status"] == "Escalated"
    ]

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Requests", len(tickets))
    col2.metric("Active Requests", len(active))
    col3.metric("Resolved Requests", len(resolved))
    col4.metric("Escalated Requests", len(escalated))

    st.divider()

    st.subheader("Ticket Distribution")

    if tickets:

        categories = {}

        for ticket in tickets:

            category = ticket["category"]

            categories[category] = (
                categories.get(category, 0) + 1
            )

        st.bar_chart(categories)

    else:

        st.info(
            "Submit employee requests to populate "
            "the operations dashboard."
        )

    st.subheader("Recent Requests")

    if tickets:

        st.dataframe(
            tickets[:10],
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No requests recorded.")

    st.subheader("Platform Capabilities")

    st.markdown("""
    - Employee self-service request intake
    - Automated incident classification
    - Priority assignment
    - Persistent ticket management
    - SLA deadline tracking
    - Operational reporting
    - Persistent audit logging
    """)


elif page == "Employee Portal":

    render_employee_portal()


elif page == "IT Helpdesk":

    render_helpdesk()

elif page == "SaaS Administration":

    render_saas_dashboard()

elif page == "Employee Lifecycle":

    render_lifecycle_dashboard()


elif page == "Audit Logs":

    st.title("Operational Audit Logs")

    logs = get_audit_logs()

    st.metric("Recorded Events", len(logs))

    if logs:

        st.dataframe(
            logs,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No audit events recorded.")


st.divider()

st.caption(
    "Intelligent IT Operations v2.0 Development | "
    "Portfolio Proof of Concept | "
    "Rule-Based Classification | "
    "Simulated Enterprise Environment"
)