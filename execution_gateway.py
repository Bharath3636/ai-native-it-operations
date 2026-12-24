import json

from database import get_connection, current_time

from approval_governance import (
    initialize_approval_database,
    record_approval_event
)

from workspace_admin import provision_user

from workspace_access import assign_department_access

from workspace_offboarding import offboard_workspace_user

from endpoint_actions import execute_endpoint_action

from endpoint_security import update_device_compliance

from license_optimization import reclaim_license

from compliance_reporting import (
    initialize_compliance_reporting
)


def initialize_execution_gateway():

    initialize_approval_database()
    initialize_compliance_reporting()

    with get_connection() as conn:

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS execution_logs (
                request_id TEXT PRIMARY KEY,
                action TEXT NOT NULL,
                resource TEXT NOT NULL,
                executed_by TEXT NOT NULL,
                status TEXT NOT NULL,
                result TEXT,
                started_at TEXT NOT NULL,
                completed_at TEXT,
                FOREIGN KEY(request_id)
                    REFERENCES approval_requests(request_id)
            )
            """
        )


def dispatch_action(request, executed_by):

    action = request["action"]
    resource = request["resource"]
    reason = request["reason"]

    payload = json.loads(request["payload"])

    if action == "Provision User":

        return provision_user(
            resource,
            payload["full_name"],
            payload["department"],
            payload["office"],
            performed_by=executed_by,
            approved=True
        )

    if action == "Assign Department Access":

        return assign_department_access(
            resource,
            performed_by=executed_by,
            approved=True
        )

    if action == "Offboard User":

        return offboard_workspace_user(
            resource,
            performed_by=executed_by,
            approved=True
        )

    if action in (
        "Remote Lock",
        "Remote Wipe",
        "Recover Device"
    ):

        return execute_endpoint_action(
            resource,
            action,
            reason,
            performed_by=executed_by,
            approved=True,
            confirmation=payload.get(
                "confirmation", ""
            )
        )

    if action == "Reclaim License":

        return reclaim_license(
            resource,
            payload["application"],
            performed_by=executed_by,
            approved=True
        )

    if action == "Update Device Compliance":

        return update_device_compliance(
            resource,
            payload["encryption_enabled"],
            payload["edr_enabled"],
            payload["patch_compliant"],
            performed_by=executed_by,
            approved=True
        )

    return {
        "status": "Failed",
        "message": "Unsupported execution action."
    }


def execute_approved_request(
    request_id,
    executed_by
):

    if not isinstance(executed_by, str):

        return {
            "status": "Failed",
            "message": "Invalid executor."
        }

    executed_by = executed_by.strip().lower()

    if not executed_by:

        return {
            "status": "Failed",
            "message": "Executor identity required."
        }

    with get_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        request = conn.execute(
            """
            SELECT *
            FROM approval_requests
            WHERE request_id = ?
            """,
            (request_id,)
        ).fetchone()

        if request is None:

            return {
                "status": "Failed",
                "message": "Approval request not found."
            }

        request = dict(request)

        if request["status"] != "Approved":

            record_approval_event(
                conn,
                request_id,
                "Unauthorized Execution Attempt",
                executed_by,
                "Blocked"
            )

            return {
                "status": "Blocked",
                "message": "Approved request required."
            }

        if (
            not request["reviewed_by"]
            or request["reviewed_by"]
            == request["requested_by"]
        ):

            return {
                "status": "Blocked",
                "message": "Independent approval required."
            }

        existing = conn.execute(
            """
            SELECT status
            FROM execution_logs
            WHERE request_id = ?
            """,
            (request_id,)
        ).fetchone()

        if existing:

            record_approval_event(
                conn,
                request_id,
                "Replay Attempt",
                executed_by,
                "Blocked"
            )

            return {
                "status": "Blocked",
                "message": "Request already submitted for execution."
            }

        conn.execute(
            """
            INSERT INTO execution_logs (
                request_id,
                action,
                resource,
                executed_by,
                status,
                started_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                request_id,
                request["action"],
                request["resource"],
                executed_by,
                "Executing",
                current_time()
            )
        )

        record_approval_event(
            conn,
            request_id,
            "Execution Started",
            executed_by,
            "Executing"
        )

    try:

        result = dispatch_action(
            request,
            executed_by
        )

        final_status = (
            "Completed"
            if result.get("status") in (
                "Simulated Success",
                "Skipped"
            )
            else "Requires Review"
        )

    except Exception as error:

        result = {
            "status": "Failed",
            "error_type": type(error).__name__
        }

        final_status = "Requires Review"

    with get_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        conn.execute(
            """
            UPDATE execution_logs
            SET status = ?,
                result = ?,
                completed_at = ?
            WHERE request_id = ?
            """,
            (
                final_status,
                json.dumps(result),
                current_time(),
                request_id
            )
        )

        record_approval_event(
            conn,
            request_id,
            "Execution Finished",
            executed_by,
            final_status
        )

    return {
        "status": final_status,
        "request_id": request_id,
        "action": request["action"],
        "resource": request["resource"],
        "result": result,
        "simulation": True
    }


def get_execution_logs():

    with get_connection() as conn:

        rows = conn.execute(
            """
            SELECT *
            FROM execution_logs
            ORDER BY started_at DESC
            """
        ).fetchall()

    return [dict(row) for row in rows]


def get_execution_summary():

    logs = get_execution_logs()

    return {
        "total_executions": len(logs),

        "completed_executions": sum(
            item["status"] == "Completed"
            for item in logs
        ),

        "executions_requiring_review": sum(
            item["status"] == "Requires Review"
            for item in logs
        ),

        "executions_in_progress": sum(
            item["status"] == "Executing"
            for item in logs
        ),

        "approval_required": True,
        "replay_prevention": True,
        "environment": "Simulation"
    }


if __name__ == "__main__":

    initialize_execution_gateway()

    print("CONTROLLED EXECUTION GATEWAY")
    print("=" * 50)

    print(
        json.dumps(
            get_execution_summary(),
            indent=2
        )
    )

    print()
    print("Independent approval required.")
    print("Duplicate execution blocked.")
    print("Environment: Simulation.")