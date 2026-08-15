"""Unit tests for multi-agent architecture and model configuration."""

from legal_agent.agent import due_diligence_agent, root_agent


def test_root_agent_model_and_sub_agents():
    assert root_agent.name == "legal_expert"
    assert root_agent.model in ("gemini-2.5-flash", "gemini-3.6-flash")
    assert len(root_agent.sub_agents) == 1
    assert root_agent.sub_agents[0].name == "due_diligence_agent"


def test_due_diligence_sub_agent_tools_and_model():
    assert due_diligence_agent.name == "due_diligence_agent"
    assert due_diligence_agent.model in ("gemini-2.5-flash", "gemini-3.6-flash")
    assert len(due_diligence_agent.tools) == 3
    tool_names = [getattr(t, "__name__", str(t)) for t in due_diligence_agent.tools]
    assert "perform_due_diligence_audit" in tool_names
