"""Legal research tools with Pydantic schema validation, descriptive recovery error handling, PII redaction, and OpenTelemetry tracing."""

from typing import Dict, List, Optional
from pydantic import BaseModel, Field

from .telemetry import get_tracer, logger, sanitize_data

tracer = get_tracer()

# Mock internal database of legal precedents and statutes
PRECEDENT_DATABASE = [
    {
        "case_id": "PREC-2023-881",
        "title": "Nova Corp v. Apex Solutions",
        "court": "Superior Court of Appeals",
        "topic": "contract breach",
        "year": 2023,
        "summary": "Held that material failure to deliver custom software within agreed deadline constitutes a fundamental contract breach permitting contract termination and full restitution.",
        "citations": ["452 S.C.A. 112", "SCA-2023-881"],
    },
    {
        "case_id": "PREC-2022-412",
        "title": "State Infrastructure Board v. BuildCo",
        "court": "High Court of Commercial Arbitration",
        "topic": "force majeure",
        "year": 2022,
        "summary": "Supply chain disruptions do not automatically constitute force majeure unless explicitly enumerated in the contract risk allocation clauses.",
        "citations": ["388 HCCA 90"],
    },
]

STATUTE_DATABASE = {
    "STAT-CIVIL-101": {
        "statute_id": "STAT-CIVIL-101",
        "title": "Civil Obligations Code - Article 101: Breach Remedies",
        "jurisdiction": "Federal",
        "key_articles": [
            "Art. 101.1: Non-performance grants aggrieved party right to specific performance or dissolution.",
            "Art. 101.2: Compensatory damages apply when non-performance results from willful misconduct or gross negligence.",
        ],
        "notes": "Amended in 2021 to incorporate electronic contract enforcement standards.",
    }
}


# -----------------------------------------------------------------------------
# Pydantic Schemas for Input / Output Validation
# -----------------------------------------------------------------------------
class PrecedentSearchInput(BaseModel):
    query: str = Field(
        ...,
        description="Search keywords or legal topic (e.g., 'contract breach', 'force majeure', 'warranty').",
        min_length=2,
    )
    max_results: int = Field(
        default=3,
        description="Maximum number of relevant precedent records to return.",
        ge=1,
        le=10,
    )


class PrecedentItem(BaseModel):
    case_id: str
    title: str
    court: str
    topic: str
    year: int
    summary: str
    citations: List[str]


class PrecedentSearchOutput(BaseModel):
    success: bool
    query: str
    total_found: int
    results: List[PrecedentItem]
    recovery_instructions: Optional[str] = None


class StatuteLookupInput(BaseModel):
    statute_id: str = Field(
        ...,
        description="Exact statute identifier (e.g. 'STAT-CIVIL-101').",
        min_length=3,
    )


class StatuteLookupOutput(BaseModel):
    success: bool
    statute_id: str
    title: Optional[str] = None
    jurisdiction: Optional[str] = None
    key_articles: List[str] = Field(default_factory=list)
    notes: Optional[str] = None
    error_message: Optional[str] = None
    recovery_instructions: Optional[str] = None


class DueDiligenceInput(BaseModel):
    entity_name: str = Field(..., description="Name of the corporation or entity being audited.")
    contract_type: str = Field(..., description="Type of contract or transaction (e.g., 'M&A', 'Vendor Supply', 'IP Licensing').")
    risk_threshold: Optional[str] = Field(default="medium", description="Risk assessment sensitivity level ('low', 'medium', 'high').")


class DueDiligenceOutput(BaseModel):
    success: bool
    entity_name: str
    contract_type: str
    risk_level: str
    findings: List[str]
    recommendations: List[str]
    requires_human_approval: bool
    recovery_instructions: Optional[str] = None


# -----------------------------------------------------------------------------
# Tool Functions
# -----------------------------------------------------------------------------
def search_legal_precedents(query: str, max_results: int = 3) -> Dict:
    """Searches legal precedent databases for judicial rulings matching query terms.

    Args:
        query: Search keywords or legal topic.
        max_results: Maximum number of relevant precedent records to return.

    Returns:
        Structured PrecedentSearchOutput dictionary with precedents or error recovery instructions.
    """
    with tracer.start_as_current_span("search_legal_precedents") as span:
        intent = f"Search legal precedents for query '{query}'"
        span.set_attribute("intent", intent)

        try:
            # 1. Input Validation via Pydantic
            validated_input = PrecedentSearchInput(query=query, max_results=max_results)
            clean_query = validated_input.query.lower()

            # 2. Search Execution
            matches = [
                item for item in PRECEDENT_DATABASE
                if clean_query in item["topic"].lower()
                or clean_query in item["title"].lower()
                or clean_query in item["summary"].lower()
            ][: validated_input.max_results]

            output = PrecedentSearchOutput(
                success=True,
                query=validated_input.query,
                total_found=len(matches),
                results=[PrecedentItem(**item) for item in matches],
            )

            outcome = f"Found {len(matches)} precedents for query '{validated_input.query}'"
            logger.info(
                "Successfully executed precedent search",
                extra={
                    "intent": intent,
                    "outcome": outcome,
                    "tool_name": "search_legal_precedents",
                },
            )
            return sanitize_data(output.model_dump())

        except Exception as e:
            error_msg = f"Failed precedent search: {str(e)}"
            recovery = (
                "Descriptive Recovery Instructions: Precedent search failed. Please refine your search query keywords "
                "(e.g., use 'contract breach' or 'force majeure') or decrease max_results. Alternatively, query specific "
                "statutes using lookup_statute_details."
            )
            output = PrecedentSearchOutput(
                success=False,
                query=query,
                total_found=0,
                results=[],
                recovery_instructions=recovery,
            )
            logger.error(
                error_msg,
                extra={
                    "intent": intent,
                    "outcome": recovery,
                    "tool_name": "search_legal_precedents",
                    "error_code": "PRECEDENT_SEARCH_ERROR",
                },
            )
            return sanitize_data(output.model_dump())


def lookup_statute_details(statute_id: str) -> Dict:
    """Retrieves full statutory details and key articles for a given statute identifier.

    Args:
        statute_id: Exact statute identifier (e.g. 'STAT-CIVIL-101').

    Returns:
        Structured StatuteLookupOutput dictionary with statutory details or recovery instructions.
    """
    with tracer.start_as_current_span("lookup_statute_details") as span:
        intent = f"Lookup details for statute '{statute_id}'"
        span.set_attribute("intent", intent)

        try:
            # 1. Input Validation via Pydantic
            validated_input = StatuteLookupInput(statute_id=statute_id)
            clean_id = validated_input.statute_id.upper().strip()

            if clean_id not in STATUTE_DATABASE:
                recovery = (
                    f"Descriptive Recovery Instructions: Statute ID '{statute_id}' was not found in the database. "
                    f"Please verify the statute ID format (e.g., 'STAT-CIVIL-101') or perform a general keyword search "
                    f"using search_legal_precedents."
                )
                output = StatuteLookupOutput(
                    success=False,
                    statute_id=statute_id,
                    error_message=f"Statute '{statute_id}' not found.",
                    recovery_instructions=recovery,
                )
                logger.warning(
                    f"Statute ID '{statute_id}' not found",
                    extra={
                        "intent": intent,
                        "outcome": recovery,
                        "tool_name": "lookup_statute_details",
                    },
                )
                return sanitize_data(output.model_dump())

            data = STATUTE_DATABASE[clean_id]
            output = StatuteLookupOutput(
                success=True,
                statute_id=data["statute_id"],
                title=data["title"],
                jurisdiction=data["jurisdiction"],
                key_articles=data["key_articles"],
                notes=data.get("notes"),
            )

            outcome = f"Successfully retrieved details for statute '{clean_id}'"
            logger.info(
                "Successfully looked up statute",
                extra={
                    "intent": intent,
                    "outcome": outcome,
                    "tool_name": "lookup_statute_details",
                },
            )
            return sanitize_data(output.model_dump())

        except Exception as e:
            recovery = (
                "Descriptive Recovery Instructions: Invalid statute lookup parameter. "
                "Ensure the statute_id parameter is a non-empty string such as 'STAT-CIVIL-101'."
            )
            output = StatuteLookupOutput(
                success=False,
                statute_id=statute_id,
                error_message=str(e),
                recovery_instructions=recovery,
            )
            logger.error(
                f"Statute lookup exception: {str(e)}",
                extra={
                    "intent": intent,
                    "outcome": recovery,
                    "tool_name": "lookup_statute_details",
                    "error_code": "STATUTE_LOOKUP_ERROR",
                },
            )
            return sanitize_data(output.model_dump())


def perform_due_diligence_audit(entity_name: str, contract_type: str, risk_threshold: str = "medium") -> Dict:
    """Performs deep legal due diligence auditing on contracts and corporate entities.

    Args:
        entity_name: Name of the corporation or entity being audited.
        contract_type: Type of contract or transaction.
        risk_threshold: Risk sensitivity level ('low', 'medium', 'high').

    Returns:
        Structured DueDiligenceOutput with risk findings, recommendations, and human approval flag.
    """
    with tracer.start_as_current_span("perform_due_diligence_audit") as span:
        intent = f"Perform due diligence audit for '{entity_name}' on '{contract_type}'"
        span.set_attribute("intent", intent)

        try:
            validated = DueDiligenceInput(
                entity_name=entity_name,
                contract_type=contract_type,
                risk_threshold=risk_threshold,
            )

            # Simulated due diligence analysis
            findings = [
                f"Reviewed statutory compliance for {validated.entity_name} regarding {validated.contract_type}.",
                "Identified potential indemnity liability under Section 14 warranty clauses.",
                "Confirmed active status in regulatory filings.",
            ]
            recommendations = [
                "Insert liability cap clause limited to 1x annual contract value.",
                "Require dual-signature execution from authorized officers.",
            ]

            requires_hitl = validated.risk_threshold.lower() == "high" or "m&a" in validated.contract_type.lower()

            output = DueDiligenceOutput(
                success=True,
                entity_name=validated.entity_name,
                contract_type=validated.contract_type,
                risk_level=validated.risk_threshold,
                findings=findings,
                recommendations=recommendations,
                requires_human_approval=requires_hitl,
            )

            outcome = f"Completed due diligence audit. Human approval required: {requires_hitl}"
            logger.info(
                "Completed due diligence audit",
                extra={
                    "intent": intent,
                    "outcome": outcome,
                    "tool_name": "perform_due_diligence_audit",
                },
            )
            return sanitize_data(output.model_dump())

        except Exception as e:
            recovery = (
                "Descriptive Recovery Instructions: Due diligence audit failed. Please verify entity_name and contract_type parameters."
            )
            output = DueDiligenceOutput(
                success=False,
                entity_name=entity_name,
                contract_type=contract_type,
                risk_level="unknown",
                findings=[],
                recommendations=[],
                requires_human_approval=True,
                recovery_instructions=recovery,
            )
            logger.error(
                f"Due diligence audit failed: {str(e)}",
                extra={
                    "intent": intent,
                    "outcome": recovery,
                    "tool_name": "perform_due_diligence_audit",
                    "error_code": "DUE_DILIGENCE_ERROR",
                },
            )
            return sanitize_data(output.model_dump())
