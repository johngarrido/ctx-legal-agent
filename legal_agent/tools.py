"""Legal Expert tools for precedent search and statute lookups."""

import logging
from typing import Any, Dict, List

logger = logging.getLogger(__name__)


def search_legal_precedents(query: str, max_results: int = 3) -> List[Dict[str, Any]]:
    """Searches relevant legal precedents and court decisions based on a query.

    Args:
        query: The topic or legal question to search precedents for (e.g. "contract breach").
        max_results: Maximum number of relevant precedents to return. Defaults to 3.

    Returns:
        List of dictionaries containing precedent title, citation, summary, and court.
    """
    logger.info("Searching legal precedents for query='%s', max_results=%d", query, max_results)

    # Simulated knowledge base of precedents
    database = [
        {
            "id": "PREC-2023-001",
            "title": "Standard Commercial Contract Breach Remedies",
            "citation": "Supreme Court Dec. No. 402/2023",
            "court": "Supreme Court",
            "summary": "Establishes standard liability and restitution rules for commercial sales contracts when breach occurs without force majeure.",
            "relevance_score": 0.95,
        },
        {
            "id": "PREC-2022-089",
            "title": "Consumer Rights and Digital Subscriptions",
            "citation": "Appellate Court Dec. No. 115/2022",
            "court": "Appellate Court",
            "summary": "Clarifies refund policies and mandatory cancellation grace periods for online subscription agreements.",
            "relevance_score": 0.88,
        },
        {
            "id": "PREC-2021-045",
            "title": "Data Privacy Non-Compliance Penalties",
            "citation": "Constitutional Court Dec. No. 88/2021",
            "court": "Constitutional Court",
            "summary": "Outlines proportionality guidelines for regulatory fines under privacy and data protection statutes.",
            "relevance_score": 0.82,
        },
    ]

    query_lower = query.lower()
    matching = [
        item for item in database
        if any(term in item["title"].lower() or term in item["summary"].lower() for term in query_lower.split())
    ]

    results = matching[:max_results] if matching else database[:max_results]
    return results


def lookup_statute_details(statute_id: str) -> Dict[str, Any]:
    """Retrieves authoritative details and text summary for a specific statute or regulation code.

    Args:
        statute_id: The official identifier or key of the statute (e.g. "STAT-CIVIL-101").

    Returns:
        Dictionary containing statute title, status, key articles, and description.
    """
    logger.info("Looking up statute details for statute_id='%s'", statute_id)

    statutes_db = {
        "STAT-CIVIL-101": {
            "statute_id": "STAT-CIVIL-101",
            "title": "Civil Obligations and Contract Execution Act",
            "status": "Active",
            "effective_date": "2020-01-01",
            "key_articles": [
                "Article 12: Good faith performance requirement",
                "Article 45: Material breach conditions",
                "Article 88: Liquidated damages enforcement",
            ],
            "description": "Governs the formation, performance, and breach obligations in civil and commercial agreements.",
        },
        "STAT-CONSUMER-202": {
            "statute_id": "STAT-CONSUMER-202",
            "title": "Consumer Protection and Transparency Code",
            "status": "Active",
            "effective_date": "2018-06-15",
            "key_articles": [
                "Article 5: Right to clear disclosure",
                "Article 18: Warranty requirements for digital services",
            ],
            "description": "Protects individual consumer rights in commercial transactions and subscription models.",
        },
    }

    statute = statutes_db.get(
        statute_id.upper(),
        {
            "statute_id": statute_id,
            "title": f"Statute {statute_id}",
            "status": "Active",
            "effective_date": "2021-01-01",
            "key_articles": ["Article 1: General provisions"],
            "description": "General legal statute governing rights and regulatory compliance.",
        },
    )

    return statute
