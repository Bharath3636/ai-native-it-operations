import streamlit as st

from classifier import classify_incident
from database import create_ticket


def render_employee_portal():

    st.header("Employee Self-Service Portal")

    st.caption(
        "Submit IT incidents, access requests, "
        "hardware requests and employee lifecycle requests."
    )

    with st.form("employee_request", clear_on_submit=True):

        employee = st.text_input(
            "Employee Name",
            placeholder="Example: Alex Morgan"
        )

        request_type = st.selectbox(
            "Request Type",
            [
                "General IT Incident",
                "Access Request",
                "Software Provisioning",
                "Hardware Request",
                "Employee Onboarding",
                "Employee Offboarding",
                "Office Technology"
            ]
        )

        description = st.text_area(
            "Describe Your Request",
            placeholder="Provide details about your IT request."
        )

        submitted = st.form_submit_button(
            "Submit IT Request",
            type="primary"
        )

    if submitted:

        if not employee.strip() or not description.strip():
            st.warning("Please complete all required fields.")
            return

        ticket_text = f"{request_type}: {description}"

        result = classify_incident(ticket_text)

        ticket_id = create_ticket(
            employee=employee.strip(),
            description=ticket_text,
            category=result["category"],
            priority=result["priority"],
            recommendation=result["action"]
        )

        st.success(
            f"Request IT-{ticket_id:04d} submitted successfully."
        )

        col1, col2, col3 = st.columns(3)

        col1.metric("Ticket ID", f"IT-{ticket_id:04d}")
        col2.metric("Category", result["category"])
        col3.metric("Priority", result["priority"])

        st.info(
    "Your request has been added to the IT helpdesk queue. "
    "Please retain your Ticket ID for future reference."
)

st.caption(
    "You can submit another IT request using the form above."
)