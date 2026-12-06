import streamlit as st

from saas_automation import (
    SUPPORTED_APPLICATIONS,
    initialize_saas_database,
    manage_account,
    get_saas_accounts,
    get_provisioning_logs
)


def render_saas_dashboard():

    initialize_saas_database()

    st.header("SaaS Administration")

    st.caption(
        "Centralized account provisioning, "
        "deprovisioning and access governance."
    )

    st.warning(
        "Simulation environment. No live SaaS accounts "
        "are created or modified."
    )

    accounts = get_saas_accounts()
    logs = get_provisioning_logs()

    active = [
        account for account in accounts
        if account["status"] == "Active"
    ]

    deactivated = [
        account for account in accounts
        if account["status"] == "Deactivated"
    ]

    blocked = [
        log for log in logs
        if log["status"] == "Blocked"
    ]

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Supported Apps", len(SUPPORTED_APPLICATIONS))
    col2.metric("Active Accounts", len(active))
    col3.metric("Deactivated", len(deactivated))
    col4.metric("Blocked Actions", len(blocked))

    st.divider()

    st.subheader("Manage Employee Access")

    with st.form(
        "saas_access_form",
        clear_on_submit=True
    ):

        employee = st.text_input(
            "Employee Email",
            placeholder="alex@example.com"
        )

        applications = st.multiselect(
            "Select Applications",
            SUPPORTED_APPLICATIONS
        )

        action = st.selectbox(
            "Requested Action",
            ["Provision", "Deprovision"]
        )

        approved = st.checkbox(
            "Approve the simulated administrative action"
        )

        submitted = st.form_submit_button(
            "Execute Workflow",
            type="primary"
        )

    if submitted:

        if not employee.strip() or not applications:

            st.warning(
                "Enter an employee identifier and "
                "select at least one application."
            )

        else:

            for application in applications:

                result = manage_account(
                    employee,
                    application,
                    action,
                    approved
                )

                message = (
                    f"{application}: "
                    f"{result['status']} - "
                    f"{result['message']}"
                )

                if result["status"] == "Simulated Success":
                    st.success(message)

                elif result["status"] == "Skipped":
                    st.info(message)

                else:
                    st.warning(message)

            st.info(
                "Workflow results have been recorded "
                "in the provisioning audit history."
            )

    st.divider()

    st.subheader("Employee Account Inventory")

    accounts = get_saas_accounts()

    if accounts:

        st.dataframe(
            accounts,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No employee accounts recorded.")

    st.subheader("Provisioning Audit History")

    logs = get_provisioning_logs()

    if logs:

        st.dataframe(
            logs,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No provisioning activity recorded.")