from collections import Counter
from hashlib import sha256

from database import current_time

from workspace_security import (
    initialize_security_database,
    scan_identity_risks
)

from endpoint_security import (
    initialize_endpoint_security_database,
    scan_endpoint_risks
)

from license_optimization import (
    initialize_license_database,
    scan_license_optimization
)


PRIORITY_SCORES = {
    "Critical": 100,
    "High": 75,
    "Medium": 50,
    "Low": 25
}


RESPONSE_TARGETS = {
    "Critical": "Immediate review",
    "High": "Within 4 hours",
    "Medium": "Within 2 business days",
    "Low": "Within 5 business days"
}


def initialize_advisor():

    initialize_security_database()
    initialize_endpoint_security_database()
    initialize_license_database()


def create_recommendation(
    category,
    resource,
    finding,
    severity,
    recommendation,
    office,
    department=None,
    potential_savings_cents=0
):

    fingerprint = (
        f"{category}|{resource}|{finding}"
    )

    recommendation_id = sha256(
        fingerprint.encode("utf-8")
    ).hexdigest()[:16]

    return {
        "recommendation_id": recommendation_id,
        "category": category,
        "resource": resource,
        "finding": finding,
        "severity": severity,
        "priority_score": PRIORITY_SCORES[severity],
        "recommended_action": recommendation,
        "response_target": RESPONSE_TARGETS[severity],
        "office": office,
        "department": department,
        "potential_monthly_savings_cents":
            potential_savings_cents,
        "human_approval_required": True,
        "execution_mode": "Advisory Only",
        "generated_at": current_time()
    }


def generate_identity_recommendations():

    recommendations = []

    for finding in scan_identity_risks():

        recommendations.append(
            create_recommendation(
                category="Identity Security",
                resource=finding["email"],
                finding=finding["finding"],
                severity=finding["severity"],
                recommendation=finding["recommendation"],
                office=finding["office"],
                department=finding["department"]
            )
        )

    return recommendations


def generate_endpoint_recommendations():

    recommendations = []

    for finding in scan_endpoint_risks():

        recommendations.append(
            create_recommendation(
                category="Endpoint Security",
                resource=finding["device_id"],
                finding=finding["finding"],
                severity=finding["severity"],
                recommendation=finding["recommendation"],
                office=finding["office"]
            )
        )

    return recommendations


def generate_license_recommendations():

    recommendations = []

    for finding in scan_license_optimization():

        resource = (
            f'{finding["employee_email"]}'
            f' | {finding["application"]}'
        )

        if finding["finding"] == "Suspended Employee License":

            recommendation = (
                "Verify employee termination, "
                "review account deactivation and "
                "reclaim the license after approval."
            )

        else:

            recommendation = (
                "Confirm application requirements "
                "with the employee or department owner "
                "before approving license reclamation."
            )

        recommendations.append(
            create_recommendation(
                category="SaaS Optimization",
                resource=resource,
                finding=finding["finding"],
                severity=finding["severity"],
                recommendation=recommendation,
                office=finding["office"],
                department=finding["department"],
                potential_savings_cents=(
                    finding["potential_monthly_savings_cents"]
                )
            )
        )

    return recommendations


def generate_operations_recommendations():

    recommendations = (
        generate_identity_recommendations()
        + generate_endpoint_recommendations()
        + generate_license_recommendations()
    )

    unique = {
        item["recommendation_id"]: item
        for item in recommendations
    }

    return sorted(
        unique.values(),
        key=lambda item: (
            -item["priority_score"],
            -item["potential_monthly_savings_cents"],
            item["category"],
            item["resource"]
        )
    )


def get_operations_summary():

    recommendations = generate_operations_recommendations()

    severity_counts = Counter(
        item["severity"]
        for item in recommendations
    )

    category_counts = Counter(
        item["category"]
        for item in recommendations
    )

    office_counts = Counter(
        item["office"]
        for item in recommendations
    )

    potential_savings = sum(
        item["potential_monthly_savings_cents"]
        for item in recommendations
    )

    if severity_counts["Critical"]:

        posture = "Critical Attention Required"

    elif severity_counts["High"]:

        posture = "High Priority Review Required"

    elif recommendations:

        posture = "Improvement Opportunities Identified"

    else:

        posture = "No Known Findings"

    return {
        "operational_posture": posture,
        "total_recommendations": len(recommendations),
        "critical_findings": severity_counts["Critical"],
        "high_findings": severity_counts["High"],
        "medium_findings": severity_counts["Medium"],
        "low_findings": severity_counts["Low"],
        "findings_by_category": dict(category_counts),
        "findings_by_office": dict(office_counts),
        "potential_monthly_savings_usd":
            potential_savings / 100,
        "potential_annual_savings_usd":
            potential_savings * 12 / 100,
        "execution_mode": "Advisory Only",
        "generated_at": current_time()
    }


def generate_executive_briefing():

    summary = get_operations_summary()

    return (
        "CORPORATE IT OPERATIONS BRIEFING\n"
        "================================\n\n"

        f'Operational Posture: '
        f'{summary["operational_posture"]}\n\n'

        f'Total Recommendations: '
        f'{summary["total_recommendations"]}\n'

        f'Critical Findings: '
        f'{summary["critical_findings"]}\n'

        f'High Priority Findings: '
        f'{summary["high_findings"]}\n'

        f'Medium Priority Findings: '
        f'{summary["medium_findings"]}\n'

        f'Low Priority Findings: '
        f'{summary["low_findings"]}\n\n'

        f'Potential Monthly Savings: '
        f'${summary["potential_monthly_savings_usd"]:,.2f}\n'

        f'Potential Annual Savings: '
        f'${summary["potential_annual_savings_usd"]:,.2f}\n\n'

        "All recommendations require administrative review.\n"
        "No corrective actions are executed automatically.\n"
        "Findings are based on simulated operational data."
    )


if __name__ == "__main__":

    initialize_advisor()

    print("Intelligent IT Operations Advisor: Online")
    print("Identity Risk Analysis: Enabled")
    print("Endpoint Risk Analysis: Enabled")
    print("SaaS Optimization Analysis: Enabled")
    print("Risk Prioritization: Enabled")
    print("Cross-Office Reporting: Enabled")
    print("Executive Briefing: Enabled")
    print("Human Approval Requirement: Enabled")
    print("Execution Mode: Advisory Only")
    print("Environment: Simulation")

    print()
    print(generate_executive_briefing())