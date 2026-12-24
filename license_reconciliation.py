from database import get_connection

from license_optimization import (
    initialize_license_database,
    get_license_summary
)


def initialize_license_reconciliation():

    initialize_license_database()


def get_workspace_license_discrepancies():

    with get_connection() as conn:

        rows = conn.execute(
            """
            SELECT
                u.email,
                u.department,
                u.office,
                u.status AS employee_status,
                u.license_assigned,
                l.status AS inventory_status

            FROM workspace_users AS u

            LEFT JOIN software_licenses AS l
                ON u.email = l.employee_email
                AND l.application = 'Google Workspace'

            ORDER BY u.email
            """
        ).fetchall()

    findings = []

    for row in rows:

        record = dict(row)

        workspace_assigned = bool(
            record["license_assigned"]
        )

        inventory_assigned = (
            record["inventory_status"] == "Assigned"
        )

        if workspace_assigned and not inventory_assigned:

            finding = "Workspace License Missing From Inventory"

            recommendation = (
                "Verify the Workspace license assignment "
                "and reconcile the financial inventory."
            )

        elif not workspace_assigned and inventory_assigned:

            finding = "Workspace License Inventory Mismatch"

            recommendation = (
                "Verify actual license entitlement before "
                "reclaiming the inventory record."
            )

        else:

            continue

        severity = (
            "High"
            if record["employee_status"] == "Suspended"
            else "Medium"
        )

        findings.append({
            "employee_email": record["email"],
            "department": record["department"],
            "office": record["office"],
            "application": "Google Workspace",
            "employee_status": record["employee_status"],
            "workspace_license_assigned": workspace_assigned,
            "inventory_license_assigned": inventory_assigned,
            "severity": severity,
            "finding": finding,
            "recommendation": recommendation,
            "human_review_required": True,
            "simulation": True
        })

    return findings


def get_saas_account_discrepancies():

    with get_connection() as conn:

        table_exists = conn.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name = 'saas_accounts'
            """
        ).fetchone()

        if not table_exists:

            return []

        rows = conn.execute(
            """
            SELECT
                a.employee,
                a.application,
                a.status AS account_status,
                u.email,
                u.department,
                u.office,
                u.status AS employee_status,
                l.status AS inventory_status

            FROM saas_accounts AS a

            INNER JOIN workspace_users AS u
                ON LOWER(TRIM(a.employee)) = u.email

            LEFT JOIN software_licenses AS l
                ON u.email = l.employee_email
                AND a.application = l.application

            WHERE a.application != 'Google Workspace'

            ORDER BY u.email, a.application
            """
        ).fetchall()

    findings = []

    for row in rows:

        record = dict(row)

        account_active = (
            record["account_status"] == "Active"
        )

        license_assigned = (
            record["inventory_status"] == "Assigned"
        )

        if (
            account_active
            and record["employee_status"] == "Suspended"
        ):

            severity = "Critical"

            finding = "Suspended Employee Active SaaS Account"

            recommendation = (
                "Review termination evidence and revoke "
                "remaining application access after approval."
            )

        elif account_active and not license_assigned:

            severity = "Medium"

            finding = "Active Account Missing License Record"

            recommendation = (
                "Verify application entitlement and "
                "reconcile the license inventory."
            )

        elif not account_active and license_assigned:

            severity = "Medium"

            finding = "Inactive Account With Assigned License"

            recommendation = (
                "Verify billing entitlement and review "
                "license reclamation eligibility."
            )

        else:

            continue

        findings.append({
            "employee_email": record["email"],
            "department": record["department"],
            "office": record["office"],
            "application": record["application"],
            "employee_status": record["employee_status"],
            "account_active": account_active,
            "inventory_license_assigned": license_assigned,
            "severity": severity,
            "finding": finding,
            "recommendation": recommendation,
            "human_review_required": True,
            "simulation": True
        })

    return findings


def generate_license_reconciliation():

    findings = (
        get_workspace_license_discrepancies()
        + get_saas_account_discrepancies()
    )

    priorities = {
        "Critical": 0,
        "High": 1,
        "Medium": 2,
        "Low": 3
    }

    return sorted(
        findings,
        key=lambda item: (
            priorities[item["severity"]],
            item["employee_email"],
            item["application"]
        )
    )


def get_reconciliation_summary():

    findings = generate_license_reconciliation()

    financial_inventory = get_license_summary()

    return {
        "total_discrepancies": len(findings),

        "critical_discrepancies": sum(
            item["severity"] == "Critical"
            for item in findings
        ),

        "high_discrepancies": sum(
            item["severity"] == "High"
            for item in findings
        ),

        "medium_discrepancies": sum(
            item["severity"] == "Medium"
            for item in findings
        ),

        "workspace_discrepancies": sum(
            item["application"] == "Google Workspace"
            for item in findings
        ),

        "financial_source": "Software License Inventory",

        "monthly_expenditure_usd": (
            financial_inventory["monthly_expenditure_usd"]
        ),

        "annual_expenditure_usd": (
            financial_inventory["annual_expenditure_usd"]
        ),

        "execution_mode": "Advisory Only",

        "environment": "Simulation"
    }


if __name__ == "__main__":

    import json

    initialize_license_reconciliation()

    print("SAAS LICENSE RECONCILIATION")
    print("=" * 50)

    print(
        json.dumps(
            get_reconciliation_summary(),
            indent=2
        )
    )

    print()

    for finding in generate_license_reconciliation():

        print(
            f'{finding["severity"]} | '
            f'{finding["application"]} | '
            f'{finding["finding"]}'
        )

        print(finding["recommendation"])
        print()

    print("No administrative changes executed.")