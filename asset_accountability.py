from database import get_connection

from endpoint_management import (
    initialize_endpoint_database
)


OUTSTANDING_DEVICE_STATES = (
    "Enrolled",
    "Locked",
    "Wiped"
)


def initialize_asset_accountability():

    initialize_endpoint_database()


def get_outstanding_terminated_assets():

    with get_connection() as conn:

        rows = conn.execute(
            """
            SELECT
                d.device_id,
                d.hostname,
                d.serial_number,
                d.employee_email,
                d.operating_system,
                d.mdm_platform,
                d.office,
                d.status,
                d.updated_at,
                u.status AS employee_status

            FROM managed_devices AS d

            INNER JOIN workspace_users AS u
                ON d.employee_email = u.email

            WHERE u.status = 'Suspended'

            AND d.status IN (
                'Enrolled',
                'Locked',
                'Wiped'
            )

            ORDER BY d.device_id
            """
        ).fetchall()

    findings = []

    for row in rows:

        device = dict(row)

        status = device["status"]

        if status == "Enrolled":

            severity = "Critical"

            recommendation = (
                "Verify access revocation, review endpoint "
                "containment and coordinate physical recovery."
            )

        elif status == "Locked":

            severity = "High"

            recommendation = (
                "Verify containment and coordinate physical "
                "asset recovery. Maintain custody records."
            )

        else:

            severity = "High"

            recommendation = (
                "Verify wipe evidence and coordinate physical "
                "asset recovery. A wipe does not establish "
                "physical possession."
            )

        findings.append({
            **device,
            "severity": severity,
            "finding": "Outstanding Terminated Employee Asset",
            "recommendation": recommendation,
            "physical_recovery_required": True,
            "human_review_required": True,
            "simulation": True
        })

    return sorted(
        findings,
        key=lambda item: (
            0 if item["severity"] == "Critical" else 1,
            item["device_id"]
        )
    )


def get_asset_accountability_summary():

    findings = get_outstanding_terminated_assets()

    with get_connection() as conn:

        recovered = conn.execute(
            """
            SELECT COUNT(*)

            FROM managed_devices AS d

            INNER JOIN workspace_users AS u
                ON d.employee_email = u.email

            WHERE u.status = 'Suspended'
            AND d.status = 'Recovered'
            """
        ).fetchone()[0]

    return {
        "outstanding_assets": len(findings),

        "enrolled_assets": sum(
            item["status"] == "Enrolled"
            for item in findings
        ),

        "locked_assets": sum(
            item["status"] == "Locked"
            for item in findings
        ),

        "wiped_assets": sum(
            item["status"] == "Wiped"
            for item in findings
        ),

        "recorded_recovered_assets": recovered,

        "critical_assets": sum(
            item["severity"] == "Critical"
            for item in findings
        ),

        "high_priority_assets": sum(
            item["severity"] == "High"
            for item in findings
        ),

        "environment": "Simulation"
    }


if __name__ == "__main__":

    import json

    initialize_asset_accountability()

    print("ASSET ACCOUNTABILITY REPORT")
    print("=" * 50)

    print(
        json.dumps(
            get_asset_accountability_summary(),
            indent=2
        )
    )

    print()

    for asset in get_outstanding_terminated_assets():

        print(
            f'{asset["device_id"]} | '
            f'{asset["status"]} | '
            f'{asset["severity"]}'
        )

        print(asset["recommendation"])
        print()