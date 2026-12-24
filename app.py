import streamlit as st
import pandas as pd

from database import (
    initialize_database,
    get_tickets,
    get_audit_logs
)

from employee_portal import render_employee_portal
from helpdesk import render_helpdesk
from saas_dashboard import render_saas_dashboard
from lifecycle_dashboard import render_lifecycle_dashboard

from workspace_admin import get_workspace_users

from workspace_access import (
    get_group_memberships,
    get_drive_permissions
)

from workspace_security import get_security_summary
from workspace_offboarding import get_offboarding_logs

from scim_engine import (
    initialize_scim_database,
    get_scim_events
)

from endpoint_management import get_managed_devices
from endpoint_security import get_endpoint_compliance_summary
from endpoint_actions import get_endpoint_action_logs

from asset_accountability import (
    get_asset_accountability_summary,
    get_outstanding_terminated_assets
)

from license_optimization import (
    get_license_summary,
    get_license_inventory,
    get_spending_breakdown
)

from license_reconciliation import (
    generate_license_reconciliation
)

from operations_advisor import (
    initialize_advisor,
    get_operations_summary,
    generate_operations_recommendations,
    generate_executive_briefing
)

from ai_copilot import ask_copilot

from approval_governance import (
    get_approval_requests,
    get_approval_summary,
    get_approval_audit_logs
)

from execution_gateway import (
    initialize_execution_gateway,
    get_execution_logs,
    get_execution_summary
)

from compliance_reporting import (
    generate_control_assessment,
    get_compliance_summary,
    collect_compliance_evidence
)

import json


st.set_page_config(
    page_title="AI-Native IT Operations",
    page_icon="⚙️",
    layout="wide"
)


initialize_database()
initialize_advisor()
initialize_scim_database()
initialize_execution_gateway()


def show_table(records):

    if records:

        st.dataframe(
            records,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No records available.")


def percentage(value):

    if value is None:

        return "N/A"

    return f"{value:.1f}%"


def money(value):

    return f"${value:,.2f}"


def section(title, description):

    st.title(title)
    st.caption(description)
    st.divider()


st.sidebar.title("IT Operations")

st.sidebar.caption(
    "v3.0 | Corporate IT Control Center"
)

st.sidebar.divider()

page = st.sidebar.radio(
    "Navigation",
    [
        "Executive Overview",
        "Identity & Access",
        "Employee Lifecycle",
        "Endpoint Management",
        "SaaS Management",
        "AI Copilot",
        "Governance & Compliance",
        "IT Service Desk",
        "Audit Logs"
    ]
)

st.sidebar.divider()

st.sidebar.success("SQLite Storage Initialized")
st.sidebar.info("AI Provider: Local Ollama")
st.sidebar.info("Execution: Human Review")
st.sidebar.warning("Simulated Enterprise Environment")


# EXECUTIVE OVERVIEW

if page == "Executive Overview":

    section(
        "Corporate IT Operations Center",
        "Identity | Endpoints | SaaS | AI | Governance"
    )

    operations = get_operations_summary()
    identity = get_security_summary()
    endpoint = get_endpoint_compliance_summary()
    licenses = get_license_summary()
    assets = get_asset_accountability_summary()
    compliance = get_compliance_summary()

    posture = operations["operational_posture"]

    if operations["critical_findings"]:

        st.error(posture)

    elif operations["high_findings"]:

        st.warning(posture)

    else:

        st.info(posture)

    a, b, c, d = st.columns(4)

    a.metric(
        "Active Employees",
        identity["active_users"]
    )

    b.metric(
        "Managed Endpoints",
        len(get_managed_devices())
    )

    c.metric(
        "Assigned SaaS Licenses",
        licenses["assigned_licenses"]
    )

    d.metric(
        "Critical Findings",
        operations["critical_findings"]
    )

    a, b, c, d = st.columns(4)

    a.metric(
        "MFA Compliance",
        percentage(
            identity["mfa_compliance_percentage"]
        )
    )

    b.metric(
        "Endpoint Compliance",
        percentage(
            endpoint["overall_compliance_percentage"]
        )
    )

    c.metric(
        "Potential Annual Savings",
        money(
            operations["potential_annual_savings_usd"]
        )
    )

    d.metric(
        "Outstanding Assets",
        assets["outstanding_assets"]
    )

    st.divider()

    left, right = st.columns(2)

    with left:

        st.subheader("Risk Distribution")

        st.bar_chart(
            pd.DataFrame({
                "Severity": [
                    "Critical",
                    "High",
                    "Medium",
                    "Low"
                ],
                "Findings": [
                    operations["critical_findings"],
                    operations["high_findings"],
                    operations["medium_findings"],
                    operations["low_findings"]
                ]
            }).set_index("Severity")
        )

    with right:

        st.subheader("Findings by Office")

        office_data = operations["findings_by_office"]

        if office_data:

            st.bar_chart(
                pd.DataFrame.from_dict(
                    office_data,
                    orient="index",
                    columns=["Findings"]
                )
            )

        else:

            st.info("No operational findings.")

    st.subheader("Prioritized Recommendations")

    show_table([
        {
            "Severity": item["severity"],
            "Category": item["category"],
            "Finding": item["finding"],
            "Office": item["office"],
            "Recommended Action": item["recommended_action"]
        }
        for item in generate_operations_recommendations()
    ])

    st.subheader("Internal Control Assessment")

    st.metric(
        "Assessed Control Pass Rate",
        percentage(
            compliance["control_pass_percentage"]
        )
    )

    with st.expander("Executive Briefing"):

        st.text(generate_executive_briefing())


# IDENTITY AND ACCESS

elif page == "Identity & Access":

    section(
        "Identity & Access Management",
        "Simulated Google Workspace administration"
    )

    summary = get_security_summary()

    a, b, c, d = st.columns(4)

    a.metric(
        "Active Users",
        summary["active_users"]
    )

    b.metric(
        "MFA Enabled",
        summary["mfa_enabled_users"]
    )

    c.metric(
        "MFA Missing",
        summary["mfa_missing_users"]
    )

    d.metric(
        "Suspended Users",
        summary["suspended_users"]
    )

    users, groups, drives = st.tabs([
        "User Directory",
        "Group Memberships",
        "Shared Drive Access"
    ])

    with users:

        show_table(get_workspace_users())

    with groups:

        show_table(get_group_memberships())

    with drives:

        show_table(get_drive_permissions())


# EMPLOYEE LIFECYCLE

elif page == "Employee Lifecycle":

    section(
        "Employee Lifecycle Management",
        "Joiner, mover and leaver workflows"
    )

    events, offboarding, legacy = st.tabs([
        "SCIM Lifecycle Events",
        "Offboarding Evidence",
        "Legacy Lifecycle Workflow"
    ])

    with events:

        show_table(get_scim_events())

    with offboarding:

        show_table(get_offboarding_logs())

    with legacy:

        render_lifecycle_dashboard()


# ENDPOINT MANAGEMENT

elif page == "Endpoint Management":

    section(
        "Endpoint Management",
        "Simulated Jamf and Microsoft Intune inventory"
    )

    summary = get_endpoint_compliance_summary()

    a, b, c, d = st.columns(4)

    a.metric(
        "Enrolled Devices",
        summary["total_enrolled_devices"]
    )

    b.metric(
        "Encryption",
        percentage(
            summary["encryption_compliance_percentage"]
        )
    )

    c.metric(
        "EDR Protection",
        percentage(
            summary["edr_compliance_percentage"]
        )
    )

    d.metric(
        "Patch Compliance",
        percentage(
            summary["patch_compliance_percentage"]
        )
    )

    inventory, recovery, actions = st.tabs([
        "Device Inventory",
        "Asset Recovery",
        "Administrative Actions"
    ])

    with inventory:

        show_table(get_managed_devices())

    with recovery:

        assets = get_asset_accountability_summary()

        a, b, c = st.columns(3)

        a.metric(
            "Outstanding Assets",
            assets["outstanding_assets"]
        )

        b.metric(
            "Locked Assets",
            assets["locked_assets"]
        )

        c.metric(
            "Recorded Recoveries",
            assets["recorded_recovered_assets"]
        )

        show_table(
            get_outstanding_terminated_assets()
        )

    with actions:

        show_table(get_endpoint_action_logs())


# SAAS MANAGEMENT

elif page == "SaaS Management":

    section(
        "SaaS Management & Cost Optimization",
        "License inventory, expenditure and reconciliation"
    )

    summary = get_license_summary()

    a, b, c, d = st.columns(4)

    a.metric(
        "Assigned Licenses",
        summary["assigned_licenses"]
    )

    b.metric(
        "Monthly Expenditure",
        money(summary["monthly_expenditure_usd"])
    )

    c.metric(
        "Potential Annual Savings",
        money(summary["potential_annual_savings_usd"])
    )

    d.metric(
        "Reclaimed Licenses",
        summary["reclaimed_licenses"]
    )

    inventory, spending, reconciliation, legacy = st.tabs([
        "License Inventory",
        "Spending Analysis",
        "Reconciliation",
        "Legacy SaaS Administration"
    ])

    with inventory:

        show_table(get_license_inventory())

    with spending:

        breakdown = get_spending_breakdown()

        for category, records in breakdown.items():

            st.subheader(
                category.replace("_", " ").title()
            )

            st.write(records)

    with reconciliation:

        show_table(
            generate_license_reconciliation()
        )

    with legacy:

        render_saas_dashboard()


# AI COPILOT

elif page == "AI Copilot":

    section(
        "AI IT Operations Copilot",
        "Local Ollama | Qwen 2.5 | Advisory Only"
    )

    st.info(
        "The copilot analyzes simulated operational findings. "
        "It cannot execute administrative actions."
    )

    examples = [
        "Summarize our current operational posture.",
        "Identify the most urgent identity and endpoint risks.",
        "Recommend SaaS cost optimization opportunities.",
        "Review outstanding employee offboarding risks.",
        "Prepare an executive IT operations briefing."
    ]

    selected = st.selectbox(
        "Suggested Questions",
        examples
    )

    question = st.text_area(
        "Ask the Copilot",
        value=selected,
        height=100,
        max_chars=2000
    )

    if st.button(
        "Analyze Operations",
        type="primary"
    ):

        if not question.strip():

            st.warning("Enter a question.")

        else:

            with st.spinner(
                "Analyzing operational context..."
            ):

                st.session_state["copilot_result"] = (
                    ask_copilot(question)
                )

    if "copilot_result" in st.session_state:

        result = st.session_state["copilot_result"]

        a, b, c = st.columns(3)

        a.metric("Provider", result["provider"])
        b.metric("Findings", result["total_findings"])
        c.metric("Status", result["status"])

        if result["fallback_used"]:

            st.warning(
                "Local model unavailable. "
                "Deterministic advisor used."
            )

        st.markdown(result["response"])

        st.warning(
            "Human review required. "
            "No administrative actions executed."
        )


# GOVERNANCE AND COMPLIANCE

elif page == "Governance & Compliance":

    section(
        "Governance & Compliance",
        "Independent approvals and internal control evidence"
    )

    approvals = get_approval_summary()
    executions = get_execution_summary()
    compliance = get_compliance_summary()

    a, b, c, d = st.columns(4)

    a.metric(
        "Pending Approvals",
        approvals["pending_requests"]
    )

    b.metric(
        "High-Risk Pending",
        approvals["high_risk_pending"]
    )

    c.metric(
        "Completed Executions",
        executions["completed_executions"]
    )

    d.metric(
        "Controls Needing Review",
        compliance["controls_needing_review"]
    )

    requests, execution, controls, evidence = st.tabs([
        "Approval Requests",
        "Execution Evidence",
        "Control Assessment",
        "Evidence Export"
    ])

    with requests:

        show_table(get_approval_requests())

    with execution:

        show_table(get_execution_logs())

    with controls:

        show_table(generate_control_assessment())

    with evidence:

        st.warning(
            "Internal restricted evidence. "
            "Contains simulated employee and device identifiers."
        )

        if st.button("Prepare Compliance Evidence"):

            report = collect_compliance_evidence()

            report.update({
                "asset_accountability": (
                    get_outstanding_terminated_assets()
                ),
                "license_reconciliation": (
                    generate_license_reconciliation()
                ),
                "approval_requests": (
                    get_approval_requests()
                ),
                "approval_audit_logs": (
                    get_approval_audit_logs()
                ),
                "execution_evidence": (
                    get_execution_logs()
                )
            })

            st.session_state["evidence_report"] = (
                json.dumps(
                    report,
                    indent=2,
                    default=str
                )
            )

        if "evidence_report" in st.session_state:

            st.download_button(
                "Download JSON Evidence",
                data=st.session_state["evidence_report"],
                file_name="corporate_it_evidence.json",
                mime="application/json"
            )

        st.caption(
            "Internal control review only. "
            "No SOC 2 certification claim."
        )


# IT SERVICE DESK

elif page == "IT Service Desk":

    section(
        "IT Service Delivery",
        "Employee requests and helpdesk operations"
    )

    tickets = get_tickets()

    a, b, c = st.columns(3)

    a.metric("Total Tickets", len(tickets))

    b.metric(
        "Active Tickets",
        sum(
            t["status"] != "Resolved"
            for t in tickets
        )
    )

    c.metric(
        "Resolved Tickets",
        sum(
            t["status"] == "Resolved"
            for t in tickets
        )
    )

    portal, helpdesk = st.tabs([
        "Employee Portal",
        "IT Helpdesk"
    ])

    with portal:

        render_employee_portal()

    with helpdesk:

        render_helpdesk()


# AUDIT LOGS

elif page == "Audit Logs":

    section(
        "Operational Audit Logs",
        "Service delivery and approval evidence"
    )

    service, approvals, executions = st.tabs([
        "Service Desk Logs",
        "Approval Audit Logs",
        "Execution Logs"
    ])

    with service:

        show_table(get_audit_logs())

    with approvals:

        show_table(get_approval_audit_logs())

    with executions:

        show_table(get_execution_logs())


st.divider()

st.caption(
    "AI-Native IT Operations v3.0 | "
    "Portfolio Proof of Concept | "
    "Simulated Enterprise Environment | "
    "Human-Governed AI"
)