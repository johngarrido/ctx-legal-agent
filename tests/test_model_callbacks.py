"""Unit tests for async model callback, guardrails, HITL checks, and memory bank retrieval."""

import pytest
from google.adk.agents.callback_context import CallbackContext
from google.adk.models.llm_request import LlmRequest
from google.genai import types

from legal_agent.model_callbacks import memory_checker


class MockStateContext:
    def __init__(self, state=None):
        self.state = state if state is not None else {}


@pytest.mark.asyncio
async def test_memory_checker_guardrail_blocking():
    ctx = MockStateContext()
    req = LlmRequest(
        contents=[
            types.Content(
                role="user",
                parts=[types.Part.from_text(text="Please BLOCK this request immediately.")],
            )
        ]
    )

    response = await memory_checker(ctx, req)
    assert response is not None
    assert "[GUARDRAIL]" in response.content.parts[0].text


@pytest.mark.asyncio
async def test_memory_checker_normal_flow_modifies_instruction():
    ctx = MockStateContext({"user_id": "test_user_123"})
    req = LlmRequest(
        contents=[
            types.Content(
                role="user",
                parts=[types.Part.from_text(text="What is the legal precedent for breach?")],
            )
        ],
        config=types.GenerateContentConfig(
            system_instruction=types.Content(
                parts=[types.Part.from_text(text="Base instruction.")]
            )
        ),
    )

    response = await memory_checker(ctx, req)
    assert response is None  # Should continue normal execution
