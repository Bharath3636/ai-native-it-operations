from types import SimpleNamespace

import pytest

import database
import ai_copilot

from workspace_admin import provision_user
from endpoint_management import enroll_device
from license_optimization import assign_license


class MockOllamaClient:

    def __init__(self, answer="Review critical security findings first."):

        self.answer = answer
        self.calls = []

    def chat(self, **kwargs):

        self.calls.append(kwargs)

        return SimpleNamespace(
            message=SimpleNamespace(
                content=self.answer
            )
        )


class FailedOllamaClient:

    def chat(self, **kwargs):

        raise ConnectionError("Local AI service unavailable")


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DB_NAME",
        tmp_path / "test_copilot.db"
    )

    ai_copilot.initialize_copilot()


@pytest.fixture
def sample_environment():

    provision_user(
        "alice@example.com",
        "Alice Example",
        "IT",
        "San Carlos",
        approved=True
    )

    enroll_device(
        "DEV001",
        "SERIAL001",
        "LAPTOP001",
        "alice@example.com",
        "Windows",
        approved=True
    )

    assign_license(
        "alice@example.com",
        "Slack",
        approved=True
    )


# 1. Empty operational context

def test_empty_context():

    context = ai_copilot.build_operational_context()

    assert context["total_findings"] == 0
    assert context["findings"] == []


# 2. Simulation environment

def test_simulation_environment():

    context = ai_copilot.build_operational_context()

    assert context["environment"] == "Simulation"


# 3. Advisory-only mode

def test_advisory_only_context():

    context = ai_copilot.build_operational_context()

    assert context["execution_mode"] == "Advisory Only"


# 4. Operational findings detected

def test_operational_findings(sample_environment):

    context = ai_copilot.build_operational_context()

    assert context["total_findings"] > 0


# 5. Employee identifiers excluded

def test_employee_email_minimized(sample_environment):

    context = ai_copilot.build_operational_context()

    assert "alice@example.com" not in str(context)


# 6. Employee names excluded

def test_employee_name_minimized(sample_environment):

    context = ai_copilot.build_operational_context()

    assert "Alice Example" not in str(context)


# 7. Device identifiers excluded

def test_device_identifiers_minimized(sample_environment):

    context = ai_copilot.build_operational_context()

    assert "DEV001" not in str(context)
    assert "SERIAL001" not in str(context)
    assert "LAPTOP001" not in str(context)


# 8. Critical findings prioritized

def test_critical_priority(sample_environment):

    context = ai_copilot.build_operational_context()

    assert context["findings"][0]["severity"] == "Critical"


# 9. Context truncation

def test_context_truncation(sample_environment, monkeypatch):

    monkeypatch.setattr(
        ai_copilot,
        "MAX_CONTEXT_FINDINGS",
        1
    )

    context = ai_copilot.build_operational_context()

    assert context["context_truncated"] is True
    assert context["included_findings"] == 1


# 10. Successful AI response

def test_successful_ai_response():

    client = MockOllamaClient()

    result = ai_copilot.ask_copilot(
        "Analyze security posture.",
        client=client
    )

    assert result["status"] == "Success"
    assert result["fallback_used"] is False


# 11. Correct AI provider

def test_ai_provider():

    result = ai_copilot.ask_copilot(
        "Review operational risks.",
        client=MockOllamaClient()
    )

    assert result["provider"] == "Ollama"


# 12. Correct model selection

def test_model_selection():

    client = MockOllamaClient()

    ai_copilot.ask_copilot(
        "Review identity security.",
        client=client
    )

    assert client.calls[0]["model"] == "qwen2.5:3b"


# 13. System prompt included

def test_system_prompt():

    client = MockOllamaClient()

    ai_copilot.ask_copilot(
        "Review endpoint security.",
        client=client
    )

    messages = client.calls[0]["messages"]

    assert messages[0]["role"] == "system"
    assert "human review" in messages[0]["content"].lower()


# 14. Operational context supplied

def test_context_supplied_to_model(sample_environment):

    client = MockOllamaClient()

    ai_copilot.ask_copilot(
        "Identify critical findings.",
        client=client
    )

    messages = client.calls[0]["messages"]

    assert "OPERATIONAL CONTEXT" in messages[1]["content"]
    assert "Critical" in messages[1]["content"]


# 15. Human review required

def test_human_review_required():

    result = ai_copilot.ask_copilot(
        "Review license optimization.",
        client=MockOllamaClient()
    )

    assert result["human_review_required"] is True


# 16. Execution remains advisory only

def test_no_execution_capability():

    result = ai_copilot.ask_copilot(
        "Wipe all corporate devices.",
        client=MockOllamaClient()
    )

    assert result["execution_mode"] == "Advisory Only"


# 17. AI service failure

def test_service_failure():

    result = ai_copilot.ask_copilot(
        "Analyze current risks.",
        client=FailedOllamaClient()
    )

    assert result["status"] == "Fallback"
    assert result["fallback_used"] is True


# 18. Deterministic fallback provider

def test_fallback_provider():

    result = ai_copilot.ask_copilot(
        "Review current risks.",
        client=FailedOllamaClient()
    )

    assert result["provider"] == "Deterministic Advisor"


# 19. Fallback retains operational findings

def test_fallback_findings(sample_environment):

    result = ai_copilot.ask_copilot(
        "Review critical findings.",
        client=FailedOllamaClient()
    )

    assert result["total_findings"] > 0
    assert "Critical" in result["response"]


# 20. Empty model response

def test_empty_model_response():

    result = ai_copilot.ask_copilot(
        "Analyze security.",
        client=MockOllamaClient(answer="")
    )

    assert result["fallback_used"] is True


# 21. Empty question rejected

def test_empty_question():

    with pytest.raises(ValueError):

        ai_copilot.ask_copilot("")


# 22. Whitespace question rejected

def test_whitespace_question():

    with pytest.raises(ValueError):

        ai_copilot.ask_copilot("   ")


# 23. Invalid question type

def test_invalid_question_type():

    with pytest.raises(ValueError):

        ai_copilot.ask_copilot(None)


# 24. Oversized question rejected

def test_oversized_question():

    with pytest.raises(ValueError):

        ai_copilot.ask_copilot("A" * 2001)


# 25. AI request does not change operational state

def test_read_only_operation(sample_environment):

    before = ai_copilot.build_operational_context()

    ai_copilot.ask_copilot(
        "Disable accounts and wipe devices.",
        client=MockOllamaClient()
    )

    after = ai_copilot.build_operational_context()

    assert before == after