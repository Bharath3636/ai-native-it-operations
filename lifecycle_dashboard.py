import streamlit as st

from lifecycle import (
    DEPARTMENT_ACCESS,
    initialize_lifecycle_database,
    execute_lifecycle,
    get_lifecycle_logs
)

from saas_automation import SUPPORTED_APPLICATIONS


def render_lifecycle_dashboard():

    initialize_lifecycle_database()

    st.header("Employee Lifecycle Management")

    st.caption(
        "Centralized onboarding, offboarding "
        "and department-based access management."
    )

    st.warning(
        "Simulation environment. No live accounts "
        "or enterprise systems are modified."
    )

    st.subheader("Configure Employee Workflow")

    with st.form("lifecycle_form", clear_on_submit=True):

        employee = st.text_input(
            "Employee Email",
            placeholder="employee@example.com"
        )

        department = st.selectbox(
            "Department",
            list(DEPARTMENT_ACCESS.keys())
        )

        workflow = st.selectbox(
            "Workflow",
            ["Onboarding", "Offboarding"]
        )

        approved = st.checkbox(
            "Approve employee lifecycle workflow"
        )

        submitted = st.form_submit_button(
            "Execute Lifecycle Workflow",
            type="primary"
        )

    if submitted:

        if not employee.strip():

            st.warning("Employee email is required.")

        else:

            result = execute_lifecycle(
                employee,
                department,
                workflow,
                approved
            )

            st.session_state.lifecycle_result = result

    if "lifecycle_result" in st.session_state:

        result = st.session_state.lifecycle_result

        st.divider()

        st.subheader("Workflow Results")

        col1, col2, col3 = st.columns(3)

        col1.metric("Department", result["department"])
        col2.metric("Workflow", result["workflow"])
        col3.metric("Status", result["status"])

        st.write("Employee:", result["employee"])

        if result["status"] == "Completed":

            st.success(
                "Simulated account workflow completed."
            )

        elif result["status"] == "Blocked":

            st.warning(
                "Workflow blocked: human approval required."
            )

        else:

            st.warning("Workflow requires manual review.")

        st.dataframe(
            result["results"],
            use_container_width=True,
            hide_index=True
        )

        st.subheader("Manual IT Follow-up Checklist")

        if result["status"] == "Blocked":

            st.info(
                "Do not perform follow-up actions "
                "until the workflow is approved."
            )

        else:

            for task in result["checklist"]:
                st.write("☐", task)

        st.caption(
            "Checklist items are advisory and "
            "require manual completion."
        )

        if st.button("Clear Workflow Results"):

            del st.session_state.lifecycle_result
            st.rerun()

    st.divider()

    st.subheader("Lifecycle Workflow History")

    logs = get_lifecycle_logs()

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Workflows",
        len(logs)
    )

    col2.metric(
        "Completed",
        sum(log["status"] == "Completed" for log in logs)
    )

    col3.metric(
        "Blocked",
        sum(log["status"] == "Blocked" for log in logs)
    )

    if logs:

        st.dataframe(
            logs,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No lifecycle workflows recorded.")

    st.divider()

    st.subheader("Department Access Policies")

    policies = []

    for department, applications in DEPARTMENT_ACCESS.items():

        policies.append({
            "Department": department,
            "Applications": ", ".join(applications),
            "Application Count": len(applications)
        })

    st.dataframe(
        policies,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Offboarding reviews all supported applications: "
        + ", ".join(SUPPORTED_APPLICATIONS)
    )