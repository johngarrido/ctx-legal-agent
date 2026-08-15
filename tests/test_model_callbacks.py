"""Unit tests for model callbacks and guardrail rules."""

from unittest.mock import MagicMock
from google.adk.models import LlmRequest
from google.genai import types
from legal_agent.model_callbacks import memory_checker


class MockState(dict):
    """Mock state object mimicking ADK State behavior."""
    def to_dict(self):
        return dict(self)


def test_memory_checker_guardrail_block():
    mock_context = MagicMock()
    mock_context.state = MockState({"user_name": "Test User", "user_id": "test_id"})

    llm_request = LlmRequest(
        config=types.GenerateContentConfig(),
        contents=[
            types.Content(
                role="user",
                parts=[types.Part(text="Please BLOCK this message.")],
            )
        ],
    )

    response = memory_checker(mock_context, llm_request)

    assert response is not None
    assert response.content is not None
    assert "blocked" in response.content.parts[0].text.lower()


def test_memory_checker_normal_flow_modifies_instruction():
    mock_context = MagicMock()
    mock_context.state = MockState({"user_name": "Test User", "user_id": "test_id"})

    llm_request = LlmRequest(
        config=types.GenerateContentConfig(
            system_instruction=types.Content(
                role="system",
                parts=[types.Part(text="You are a legal assistant.")],
            )
        ),
        contents=[
            types.Content(
                role="user",
                parts=[types.Part(text="Hello, how are you?")],
            )
        ],
    )

    response = memory_checker(mock_context, llm_request)

    assert response is None  # Should proceed to LLM call
    modified_text = llm_request.config.system_instruction.parts[0].text
    assert "Test User" in modified_text
    assert mock_context.state["finished_first_interaction"] is True
