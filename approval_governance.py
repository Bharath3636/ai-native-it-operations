import json

from uuid import uuid4

from database import get_connection, current_time


SUPPORTED_ACTIONS = {
    "Provision User",
    "Offboard User",
    "Assign Department Access",
    "Remote Lock",
    "Remote Wipe",
    "Recover Device",
    "Reclaim License",
    "Update Device Compliance"
}


HIGH_RISK_ACTIONS = {
    "Remote Wipe",
    "Offboard User"
}


def initialize_approval_database():

    with get_connection() as conn:

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS approval_requests (
                request_id TEXT PRIMARY KEY,
                action TEXT NOT NULL,
                resource TEXT NOT NULL,
                reason TEXT NOT NULL,
                requested_by TEXT NOT NULL,
                risk_level TEXT NOT NULL,
                payload TEXT NOT NULL,
                status TEXT NOT NULL,
                reviewed_by TEXT,
                review_comment TEXT,
                created_at TEXT NOT NULL,
                reviewed_at TEXT
            )
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS approval_audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id TEXT NOT NULL,
                event TEXT NOT NULL,
                performed_by TEXT NOT NULL,
                status TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                FOREIGN KEY(request_id)
                    REFERENCES approval_requests(request_id)
            )
            """
        )


def record_approval_event(
    conn,
    request_id,
    event,
    performed_by,
    status
):

    conn.execute(
        """
        INSERT INTO approval_audit_logs (
            request_id,
            event,
            performed_by,
            status,
            timestamp
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            request_id,
            event,
            performed_by,
            status,
            current_time()
        )
    )


def create_approval_request(
    action,
    resource,
    reason,
    requested_by,
    payload=None
):

    resource = resource.strip()
    reason = reason.strip()
    requested_by = requested_by.strip().lower()

    if action not in SUPPORTED_ACTIONS:

        return {
            "status": "Failed",
            "message": "Unsupported administrative action."
        }

    if not resource or not reason or not requested_by:

        return {
            "status": "Failed",
            "message": "Required request details are missing."
        }

    if payload is None:

        payload = {}

    if not isinstance(payload, dict):

        return {
            "status": "Failed",
            "message": "Payload must be a dictionary."
        }

    try:

        serialized_payload = json.dumps(
            payload,
            sort_keys=True,
            allow_nan=False
        )

    except (TypeError, ValueError):

        return {
            "status": "Failed",
            "message": "Invalid request payload."
        }

    request_id = str(uuid4())

    risk_level = (
        "High"
        if action in HIGH_RISK_ACTIONS
        else "Standard"
    )

    with get_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        conn.execute(
            """
            INSERT INTO approval_requests (
                request_id,
                action,
                resource,
                reason,
                requested_by,
                risk_level,
                payload,
                status,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                request_id,
                action,
                resource,
                reason,
                requested_by,
                risk_level,
                serialized_payload,
                "Pending",
                current_time()
            )
        )

        record_approval_event(
            conn,
            request_id,
            "Request Created",
            requested_by,
            "Pending"
        )

    return {
        "status": "Pending",
        "request_id": request_id,
        "action": action,
        "resource": resource,
        "risk_level": risk_level,
        "simulation": True
    }


def review_approval_request(
    request_id,
    reviewed_by,
    decision,
    review_comment
):

    reviewed_by = reviewed_by.strip().lower()
    review_comment = review_comment.strip()

    if decision not in ("Approve", "Reject"):

        return {
            "status": "Failed",
            "message": "Invalid review decision."
        }

    if not reviewed_by or not review_comment:

        return {
            "status": "Failed",
            "message": "Reviewer and comment are required."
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
                "message": "Request not found."
            }

        if request["requested_by"] == reviewed_by:

            record_approval_event(
                conn,
                request_id,
                "Self Approval Attempt",
                reviewed_by,
                "Blocked"
            )

            return {
                "status": "Blocked",
                "message": "Independent reviewer required."
            }

        if request["status"] != "Pending":

            record_approval_event(
                conn,
                request_id,
                "Duplicate Review Attempt",
                reviewed_by,
                "Blocked"
            )

            return {
                "status": "Blocked",
                "message": "Request has already been reviewed."
            }

        new_status = (
            "Approved"
            if decision == "Approve"
            else "Rejected"
        )

        conn.execute(
            """
            UPDATE approval_requests
            SET status = ?,
                reviewed_by = ?,
                review_comment = ?,
                reviewed_at = ?
            WHERE request_id = ?
            """,
            (
                new_status,
                reviewed_by,
                review_comment,
                current_time(),
                request_id
            )
        )

        record_approval_event(
            conn,
            request_id,
            "Request Reviewed",
            reviewed_by,
            new_status
        )

    return {
        "status": new_status,
        "request_id": request_id,
        "reviewed_by": reviewed_by,
        "simulation": True
    }


def get_approval_requests(status=None):

    with get_connection() as conn:

        if status is None:

            rows = conn.execute(
                """
                SELECT *
                FROM approval_requests
                ORDER BY created_at DESC
                """
            ).fetchall()

        else:

            rows = conn.execute(
                """
                SELECT *
                FROM approval_requests
                WHERE status = ?
                ORDER BY created_at DESC
                """,
                (status,)
            ).fetchall()

    return [dict(row) for row in rows]


def get_approval_audit_logs():

    with get_connection() as conn:

        rows = conn.execute(
            """
            SELECT *
            FROM approval_audit_logs
            ORDER BY id DESC
            """
        ).fetchall()

    return [dict(row) for row in rows]


def get_approval_summary():

    requests = get_approval_requests()

    return {
        "total_requests": len(requests),

        "pending_requests": sum(
            item["status"] == "Pending"
            for item in requests
        ),

        "approved_requests": sum(
            item["status"] == "Approved"
            for item in requests
        ),

        "rejected_requests": sum(
            item["status"] == "Rejected"
            for item in requests
        ),

        "high_risk_pending": sum(
            item["status"] == "Pending"
            and item["risk_level"] == "High"
            for item in requests
        ),

        "independent_review_required": True,

        "execution_enabled": False,

        "environment": "Simulation"
    }


if __name__ == "__main__":

    initialize_approval_database()

    print("ADMINISTRATIVE APPROVAL GOVERNANCE")
    print("=" * 50)

    print(
        json.dumps(
            get_approval_summary(),
            indent=2
        )
    )

    print()
    print("Independent review required.")
    print("Administrative execution disabled.")