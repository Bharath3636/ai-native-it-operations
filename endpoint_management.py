from database import get_connection, current_time

from workspace_admin import initialize_workspace_database


MDM_PLATFORMS = {
    "macOS": "Jamf",
    "Windows": "Intune"
}


def initialize_endpoint_database():

    initialize_workspace_database()

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS managed_devices (
                device_id TEXT PRIMARY KEY,
                serial_number TEXT NOT NULL UNIQUE,
                hostname TEXT NOT NULL UNIQUE,
                employee_email TEXT NOT NULL,
                operating_system TEXT NOT NULL,
                mdm_platform TEXT NOT NULL,
                office TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Enrolled',
                encryption_enabled INTEGER NOT NULL DEFAULT 0,
                edr_enabled INTEGER NOT NULL DEFAULT 0,
                patch_compliant INTEGER NOT NULL DEFAULT 0,
                enrolled_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (employee_email)
                    REFERENCES workspace_users(email)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS endpoint_audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id TEXT NOT NULL,
                action TEXT NOT NULL,
                performed_by TEXT NOT NULL,
                approved INTEGER NOT NULL,
                status TEXT NOT NULL,
                timestamp TEXT NOT NULL
            )
        """)


def record_endpoint_event(
    conn,
    device_id,
    action,
    performed_by,
    approved,
    status
):

    conn.execute("""
        INSERT INTO endpoint_audit_logs (
            device_id,
            action,
            performed_by,
            approved,
            status,
            timestamp
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        device_id,
        action,
        performed_by,
        int(approved),
        status,
        current_time()
    ))


def enroll_device(
    device_id,
    serial_number,
    hostname,
    employee_email,
    operating_system,
    performed_by="IT Administrator",
    approved=False
):

    device_id = device_id.strip().upper()
    serial_number = serial_number.strip().upper()
    hostname = hostname.strip().upper()
    employee_email = employee_email.strip().lower()

    if not all([device_id, serial_number, hostname]):
        raise ValueError(
            "Device ID, serial number and hostname are required."
        )

    if operating_system not in MDM_PLATFORMS:
        raise ValueError("Unsupported operating system.")

    mdm_platform = MDM_PLATFORMS[operating_system]

    with get_connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        if not approved:

            record_endpoint_event(
                conn,
                device_id,
                "Enroll Device",
                performed_by,
                False,
                "Blocked"
            )

            return {
                "status": "Blocked",
                "message": "Human approval is required."
            }

        employee = conn.execute("""
            SELECT *
            FROM workspace_users
            WHERE email = ?
        """, (employee_email,)).fetchone()

        if not employee or employee["status"] != "Active":

            record_endpoint_event(
                conn,
                device_id,
                "Enroll Device",
                performed_by,
                True,
                "Failed"
            )

            return {
                "status": "Failed",
                "message": "Active employee required."
            }

        existing = conn.execute("""
            SELECT *
            FROM managed_devices
            WHERE device_id = ?
        """, (device_id,)).fetchone()

        if existing:

            same_device = (
                existing["serial_number"] == serial_number
                and existing["hostname"] == hostname
                and existing["employee_email"] == employee_email
                and existing["operating_system"] == operating_system
                and existing["status"] == "Enrolled"
            )

            status = (
                "Skipped"
                if same_device
                else "Failed"
            )

            record_endpoint_event(
                conn,
                device_id,
                "Enroll Device",
                performed_by,
                True,
                status
            )

            return {
                "status": status,
                "message": (
                    "Device already enrolled."
                    if same_device
                    else "Existing device requires reconciliation."
                )
            }

        conflict = conn.execute("""
            SELECT device_id
            FROM managed_devices
            WHERE serial_number = ?
               OR hostname = ?
        """, (
            serial_number,
            hostname
        )).fetchone()

        if conflict:

            record_endpoint_event(
                conn,
                device_id,
                "Enroll Device",
                performed_by,
                True,
                "Failed"
            )

            return {
                "status": "Failed",
                "message": "Duplicate serial number or hostname."
            }

        timestamp = current_time()

        conn.execute("""
            INSERT INTO managed_devices (
                device_id,
                serial_number,
                hostname,
                employee_email,
                operating_system,
                mdm_platform,
                office,
                status,
                encryption_enabled,
                edr_enabled,
                patch_compliant,
                enrolled_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            device_id,
            serial_number,
            hostname,
            employee_email,
            operating_system,
            mdm_platform,
            employee["office"],
            "Enrolled",
            0,
            0,
            0,
            timestamp,
            timestamp
        ))

        record_endpoint_event(
            conn,
            device_id,
            "Enroll Device",
            performed_by,
            True,
            "Simulated Success"
        )

        return {
            "status": "Simulated Success",
            "device_id": device_id,
            "hostname": hostname,
            "employee_email": employee_email,
            "operating_system": operating_system,
            "mdm_platform": mdm_platform,
            "office": employee["office"]
        }


def get_managed_devices():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT *
            FROM managed_devices
            ORDER BY device_id
        """).fetchall()

        return [dict(row) for row in rows]


def get_endpoint_audit_logs():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT *
            FROM endpoint_audit_logs
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]


def get_endpoint_summary():

    devices = get_managed_devices()

    return {
        "total_devices": len(devices),

        "macos_devices": sum(
            device["operating_system"] == "macOS"
            for device in devices
        ),

        "windows_devices": sum(
            device["operating_system"] == "Windows"
            for device in devices
        ),

        "jamf_devices": sum(
            device["mdm_platform"] == "Jamf"
            for device in devices
        ),

        "intune_devices": sum(
            device["mdm_platform"] == "Intune"
            for device in devices
        ),

        "san_carlos_devices": sum(
            device["office"] == "San Carlos"
            for device in devices
        ),

        "shenzhen_devices": sum(
            device["office"] == "Shenzhen"
            for device in devices
        ),

        "enrolled_devices": sum(
            device["status"] == "Enrolled"
            for device in devices
        )
    }


if __name__ == "__main__":

    initialize_endpoint_database()

    print("Enterprise Endpoint Management Engine: Online")
    print("Jamf macOS Management: Simulated")
    print("Microsoft Intune Management: Simulated")
    print("Device Inventory: Enabled")
    print("Employee Device Mapping: Enabled")
    print("Multi-Office Management: Enabled")
    print("Duplicate Device Prevention: Enabled")
    print("Human Approval Guardrail: Enabled")
    print("Endpoint Audit Logging: Enabled")
    print("Environment: Simulation")