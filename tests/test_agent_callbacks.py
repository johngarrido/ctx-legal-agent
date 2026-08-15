"""Unit tests for async agent state initialization callback."""

import pytest
from google.adk.agents.callback_context import CallbackContext
from legal_agent.agent_callbacks import state_init


class MockStateContext:
    def __init__(self, state=None):
        self.state = state if state is not None else {}
        self.agent_name = "test_agent"


@pytest.mark.asyncio
async def test_state_init_async_execution():
    ctx = MockStateContext({"user_name": "John Doe john@example.com"})
    await state_init(ctx)

    assert ctx.state["turns_count"] == 1
    assert ctx.state["session_status"] == "active"
    assert "john@example.com" not in ctx.state["user_name"]
    assert "[REDACTED_EMAIL]" in ctx.state["user_name"]


@pytest.mark.asyncio
async def test_state_init_increments_turns():
    ctx = MockStateContext({"turns_count": 3})
    await state_init(ctx)

    assert ctx.state["turns_count"] == 4
