"""Unit tests for tools: Pydantic validation schemas, error recovery instructions, PII redaction, and due diligence."""

from legal_agent.tools import (
    lookup_statute_details,
    perform_due_diligence_audit,
    search_legal_precedents,
)


def test_search_legal_precedents_success():
    res = search_legal_precedents("contract breach", max_results=2)
    assert res["success"] is True
    assert res["total_found"] > 0
    assert len(res["results"]) <= 2
    assert "Nova Corp" in res["results"][0]["title"]


def test_search_legal_precedents_redacts_pii():
    res = search_legal_precedents("contact counsel at test@example.com for breach")
    assert res["success"] is True
    assert "test@example.com" not in res["query"]


def test_lookup_statute_details_success():
    res = lookup_statute_details("STAT-CIVIL-101")
    assert res["success"] is True
    assert res["statute_id"] == "STAT-CIVIL-101"
    assert "Breach Remedies" in res["title"]


def test_lookup_statute_details_invalid_id_returns_recovery_instructions():
    res = lookup_statute_details("INVALID-ID-999")
    assert res["success"] is False
    assert "recovery_instructions" in res
    assert "STAT-CIVIL-101" in res["recovery_instructions"]


def test_perform_due_diligence_audit_success():
    res = perform_due_diligence_audit("Acme Corp", "M&A Contract Review", risk_threshold="high")
    assert res["success"] is True
    assert res["entity_name"] == "Acme Corp"
    assert res["requires_human_approval"] is True
    assert len(res["findings"]) > 0
    assert len(res["recommendations"]) > 0
