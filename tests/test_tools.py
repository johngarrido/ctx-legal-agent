"""Unit tests for legal agent tools."""

from legal_agent.tools import lookup_statute_details, search_legal_precedents


def test_search_legal_precedents():
    results = search_legal_precedents("contract breach", max_results=2)
    assert isinstance(results, list)
    assert len(results) <= 2
    assert "title" in results[0]
    assert "citation" in results[0]


def test_lookup_statute_details():
    statute = lookup_statute_details("STAT-CIVIL-101")
    assert isinstance(statute, dict)
    assert statute["statute_id"] == "STAT-CIVIL-101"
    assert "title" in statute
    assert "key_articles" in statute
