import streamlit as st
from classifier import classify_incident
from remediation import execute_remediation
from datetime import datetime

st.set_page_config(
    page_title="Intelligent IT Operations",
    page_icon="⚙️",
    layout="wide"
)

st.title("Intelligent IT Operations")
st.caption("Incident Triage | Automation | Security Guardrails")

if "audit_logs" not in st.session_state:
    st.session_state.audit_logs = []

st.sidebar.title("System Overview")
st.sidebar.success("Classification Engine: Online")
st.sidebar.success("Remediation Engine: Online")
st.sidebar.info("Environment: Simulation")

st.header("Employee Incident Submission")

ticket = st.text_area(
    "Describe the IT issue:",
    placeholder="Example: My Okta account is locked."
)

if st.button("Analyze Incident"):
    if ticket.strip():
        st.session_state.result = classify_incident(ticket)
        st.session_state.ticket = ticket
    else:
        st.warning("Please enter an incident.")

if "result" in st.session_state:

    result = st.session_state.result

    st.header("Incident Analysis")

    col1, col2 = st.columns(2)

    col1.metric("Category", result["category"])
    col2.metric("Priority", result["priority"])

    st.info(result["action"])

    st.header("Security & Remediation")

    approved = st.checkbox(
        "I approve the simulated remediation"
    )

    if st.button("Execute Remediation"):

        response = execute_remediation(
            result["category"],
            approved
        )

        if response["status"] == "Simulated Success":
            st.success(response["message"])
        else:
            st.warning(response["message"])

        st.session_state.audit_logs.append({
            "Time": datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
            "Category": result["category"],
            "Approved": approved,
            "Status": response["status"]
        })

st.divider()

st.header("Operational Metrics")

logs = st.session_state.audit_logs

col1, col2, col3 = st.columns(3)

col1.metric("Remediation Attempts", len(logs))

col2.metric(
    "Successful",
    sum(log["Status"] == "Simulated Success" for log in logs)
)

col3.metric(
    "Blocked",
    sum(log["Status"] == "Blocked" for log in logs)
)

st.header("Audit Logs")

if logs:
    st.dataframe(logs, use_container_width=True)
else:
    st.info("No remediation activity recorded yet.")

st.caption(
    "Portfolio proof of concept | Rule-based triage | "
    "Simulated remediation | Human approval controls"
)