def classify_incident(ticket):
    ticket = ticket.lower()

    categories = {
        "Employee Lifecycle": {
            "keywords": [
                "onboarding", "offboarding",
                "new employee", "new hire",
                "termination", "departing employee",
                "deprovision"
            ],
            "priority": "High",
            "action": "Review employee lifecycle and access requirements."
        },
        "Identity & Access": {
            "keywords": [
                "password", "mfa", "locked",
                "login", "okta", "sso",
                "permission", "authentication"
            ],
            "priority": "High",
            "action": "Verify account status and authentication settings."
        },
        "Network": {
            "keywords": [
                "wifi", "wi-fi", "vpn",
                "dns", "internet", "meraki",
                "network", "ethernet"
            ],
            "priority": "High",
            "action": "Check network connectivity and DNS configuration."
        },
        "Endpoint": {
            "keywords": [
                "laptop", "patch", "device",
                "intune", "compliance", "macos",
                "jamf", "printer", "hardware",
                "monitor"
            ],
            "priority": "Medium",
            "action": "Check device health and endpoint compliance."
        },
        "SaaS Applications": {
            "keywords": [
                "outlook", "teams", "slack",
                "office", "365", "zoom",
                "notion", "google workspace",
                "gmail", "software", "license"
            ],
            "priority": "Medium",
            "action": "Verify application access and licensing."
        },
        "Office Technology": {
            "keywords": [
                "conference room", "meeting room",
                "soundbar", "projector",
                "microphone", "camera", "av setup"
            ],
            "priority": "Medium",
            "action": "Inspect office AV equipment and connectivity."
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