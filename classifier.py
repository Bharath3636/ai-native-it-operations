def classify_incident(ticket):
    ticket = ticket.lower()

    categories = {
        "Identity & Access": {
            "keywords": ["password", "mfa", "locked", "login", "okta"],
            "priority": "High",
            "action": "Verify account status and authentication settings."
        },
        "Network": {
            "keywords": ["wifi", "wi-fi", "vpn", "dns", "internet"],
            "priority": "High",
            "action": "Check network connectivity and DNS configuration."
        },
        "Endpoint": {
            "keywords": ["laptop", "patch", "device", "intune", "compliance"],
            "priority": "Medium",
            "action": "Check device health and endpoint compliance."
        },
        "SaaS Applications": {
            "keywords": ["outlook", "teams", "slack", "office", "365"],
            "priority": "Medium",
            "action": "Verify application access and licensing."
        },
        "Employee Lifecycle": {
            "keywords": ["onboarding", "offboarding", "new employee"],
            "priority": "High",
            "action": "Review employee provisioning and access permissions."
        }
    }

    for category, details in categories.items():
        if any(word in ticket for word in details["keywords"]):
            return {
                "category": category,
                "priority": details["priority"],
                "action": details["action"]
            }

    return {
        "category": "Unclassified",
        "priority": "Needs Review",
        "action": "Escalate to an IT engineer for investigation."
    }


if __name__ == "__main__":
    ticket = input("Enter IT support issue: ")
    result = classify_incident(ticket)

    print("\n--- Incident Analysis ---")
    print("Category:", result["category"])
    print("Priority:", result["priority"])
    print("Recommended Action:", result["action"])