"""Unit tests for agent state initialization callbacks."""

from unittest.mock import MagicMock
from legal_agent.agent_callbacks import state_init


class MockState(dict):
    """Mock state object mimicking ADK State behavior."""
    def to_dict(self):
        return dict(self)


def test_state_init_first_time():
    mock_context = MagicMock()
    mock_context.state = MockState()

    result = state_init(mock_context)

    assert result is None
    assert mock_context.state["user_id"] == "garrido"
    assert mock_context.state["user_name"] == "João Garrido"
    assert mock_context.state["user_tier"] == "Premium"


def test_state_init_subsequent_interaction():
    mock_context = MagicMock()
    mock_context.state = MockState({"user_name": "João Garrido", "user_id": "garrido"})

    result = state_init(mock_context)

    assert result is None
    assert mock_context.state["first_interaction"] is False
