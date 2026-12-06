from datetime import datetime


def execute_remediation(category, approved=False):

    actions = {
        "Identity & Access": "Initiate account recovery workflow",
        "Network": "Initiate network diagnostic workflow",
        "Endpoint": "Initiate endpoint compliance remediation",
        "SaaS Applications": "Initiate application access review",
       "Employee Lifecycle": "Initiate employee lifecycle workflow",
	"Office Technology": "Initiate office AV diagnostic workflow"
    }

    if category not in actions:
        return {
            "status": "Escalated",
            "message": "Manual investigation required."
        }

    if not approved:
        return {
            "status": "Blocked",
            "message": "Human approval required before remediation."
        }

    return {
        "status": "Simulated Success",
        "message": actions[category],
        "timestamp": datetime.now().isoformat()
    }


if __name__ == "__main__":

    print("--- Security Guardrail Test ---")

    print("\nWithout Approval:")
    print(execute_remediation("Identity & Access", False))

    print("\nWith Approval:")
    print(execute_remediation("Identity & Access", True))