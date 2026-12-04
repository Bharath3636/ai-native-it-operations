from classifier import classify_incident
from remediation import execute_remediation


def test_identity():
    result = classify_incident("My Okta account is locked")
    assert result["category"] == "Identity & Access"


def test_network():
    result = classify_incident("VPN is not working")
    assert result["category"] == "Network"


def test_endpoint():
    result = classify_incident("Laptop needs security patches")
    assert result["category"] == "Endpoint"


def test_saas():
    result = classify_incident("Microsoft 365 is unavailable")
    assert result["category"] == "SaaS Applications"


def test_employee_lifecycle():
    result = classify_incident("New employee onboarding")
    assert result["category"] == "Employee Lifecycle"


def test_unknown_incident():
    result = classify_incident("Unexpected problem")
    assert result["category"] == "Unclassified"


def test_unauthorized_remediation():
    result = execute_remediation("Identity & Access", False)
    assert result["status"] == "Blocked"


def test_approved_remediation():
    result = execute_remediation("Identity & Access", True)
    assert result["status"] == "Simulated Success"


def test_unknown_remediation():
    result = execute_remediation("Unclassified", True)
    assert result["status"] == "Escalated"