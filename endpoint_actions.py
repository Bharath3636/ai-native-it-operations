from database import get_connection, current_time

from endpoint_management import (
    initialize_endpoint_database,
    record_endpoint_event
)


SUPPORTED_ACTIONS = {
    "Remote Lock": "Locked",
    "Remote Wipe": "Wiped",
    "Recover Device": "Recovered"
}


ALLOWED_TRANSITIONS = {
    "Enrolled": [
        "Remote Lock",
        "Remote Wipe",
        "Recover Device"
    ],
    "Locked": [
        "Remote Wipe",
        "Recover Device"
    ],
    "Wiped": [
        "Recover Device"
    ],
    "Recovered": []
}


def initialize_endpoint_actions_database():

    initialize_endpoint_database()

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS endpoint_action_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id TEXT NOT NULL,
                action TEXT NOT NULL,
                previous_status TEXT NOT NULL,
                new_status TEXT NOT NULL,
                reason TEXT NOT NULL,
                performed_by TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                FOREIGN KEY (device_id)
                    REFERENCES managed_devices(device_id)
            )
        """)


def execute_endpoint_action(
    device_id,
    action,
    reason,
    performed_by="IT Administrator",
    approved=False,
    confirmation=""
):

    device_id = device_id.strip().upper()
    reason = reason.strip()

    if action not in SUPPORTED_ACTIONS:
        raise ValueError("Unsupported endpoint action.")

    if not reason:
        raise ValueError("An administrative reason is required.")

    with get_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        def respond(status, message):

            record_endpoint_event(
                conn,
                device_id,
                action,
                performed_by,
                approved,
                status
            )

            return {
                "status": status,
                "device_id": device_id,
                "message": message
            }

        if approved is not True:

            return respond(
                "Blocked",
                "Human approval is required."
            )

        device = conn.execute("""
            SELECT *
            FROM managed_devices
            WHERE device_id = ?
        """, (device_id,)).fetchone()

        if not device:

            return respond(
                "Failed",
                "Device not found."
            )

        previous_status = device["status"]
        new_status = SUPPORTED_ACTIONS[action]

        if previous_status == new_status:

            return respond(
                "Skipped",
                "Device is already in the requested state."
            )

        if action not in ALLOWED_TRANSITIONS.get(
            previous_status, []
        ):

            return respond(
                "Failed",
                "Invalid device state transition."
            )

        if action == "Remote Wipe":

            required_confirmation = f"WIPE {device_id}"

            if confirmation != required_confirmation:

                return respond(
                    "Blocked",
                    f"Confirmation required: {required_confirmation}"
                )

        timestamp = current_time()

        if action == "Remote Wipe":

            conn.execute("""
                UPDATE managed_devices
                SET status = ?,
                    encryption_enabled = 0,
                    edr_enabled = 0,
                    patch_compliant = 0,
                    updated_at = ?
                WHERE device_id = ?
            """, (
                new_status,
                timestamp,
                device_id
            ))

        else:

            conn.execute("""
                UPDATE managed_devices
                SET status = ?,
                    updated_at = ?
                WHERE device_id = ?
            """, (
                new_status,
                timestamp,
                device_id
            ))

        conn.execute("""
            INSERT INTO endpoint_action_logs (
                device_id,
                action,
                previous_status,
                new_status,
                reason,
                performed_by,
                timestamp
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            device_id,
            action,
            previous_status,
            new_status,
            reason,
            performed_by,
            timestamp
        ))

        record_endpoint_event(
            conn,
            device_id,
            action,
            performed_by,
            True,
            "Simulated Success"
        )

        return {
            "status": "Simulated Success",
            "device_id": device_id,
            "action": action,
            "previous_status": previous_status,
            "new_status": new_status,
            "reason": reason,
            "mdm_platform": device["mdm_platform"],
            "simulation": True
        }


def get_endpoint_action_logs():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT *
            FROM endpoint_action_logs
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]


def get_device_action_summary():

    with get_connection() as conn:

        devices = conn.execute("""
            SELECT status
            FROM managed_devices
        """).fetchall()

    return {
        "total_devices": len(devices),

        "enrolled_devices": sum(
            device["status"] == "Enrolled"
            for device in devices
        ),

        "locked_devices": sum(
            device["status"] == "Locked"
            for device in devices
        ),

        "wiped_devices": sum(
            device["status"] == "Wiped"
            for device in devices
        ),

        "recovered_devices": sum(
            device["status"] == "Recovered"
            for device in devices
        )
    }


if __name__ == "__main__":

    initialize_endpoint_actions_database()

    print("Remote Endpoint Management Engine: Online")
    print("Remote Lock: Simulated")
    print("Remote Wipe: Simulated")
    print("Device Recovery Tracking: Enabled")
    print("Human Approval Guardrail: Enabled")
    print("Device-Specific Wipe Confirmation: Enabled")
    print("State Transition Validation: Enabled")
    print("Transactional Execution: Enabled")
    print("Administrative Audit Logging: Enabled")
    print("Environment: Simulation")