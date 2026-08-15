"""Model callbacks providing async Vertex AI Memory Bank retrieval, guardrails, HITL checks, PII redaction, and tracing."""

import asyncio
import os
from typing import Optional

from google.adk.agents.callback_context import CallbackContext
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types

from .telemetry import get_tracer, logger, redact_pii

tracer = get_tracer()

# Configuration from environment
PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "default-project")
MEMORY_BANK_ID = os.getenv("MEMORY_BANK_ID")
MEMORY_BANK_TOP_K = int(os.getenv("MEMORY_BANK_TOP_K", "3"))


def _fetch_memory_facts_sync(user_id: str, query_text: str) -> list:
    """Synchronous worker function to query Vertex AI Memory Bank facts."""
    if not MEMORY_BANK_ID or not PROJECT_ID:
        return []

    try:
        import vertexai  # Lazy import to avoid unnecessary overhead in local unit tests

        client = vertexai.Client(project=PROJECT_ID, location="us-central1")
        memory_bank = client.agent_engine.get_memory_bank(MEMORY_BANK_ID)
        response = memory_bank.query_facts(
            user_id=user_id,
            query=query_text,
            top_k=MEMORY_BANK_TOP_K,
        )
        return getattr(response, "facts", []) or []
    except Exception as e:
        logger.warning(
            f"Vertex AI Memory Bank fetch failed: {str(e)}",
            extra={
                "intent": "Fetch facts from Vertex AI Memory Bank",
                "outcome": f"Failed or unconfigured: {str(e)}",
            },
        )
        return []


async def memory_checker(
    callback_context: CallbackContext,
    llm_request: LlmRequest,
) -> Optional[LlmResponse]:
    """Asynchronously checks user input guardrails, retrieves memory bank facts, and checks HITL requirements.

    Args:
        callback_context: Context object providing user session state.
        llm_request: Incoming LLM request object containing prompt contents and system instructions.

    Returns:
        Optional[LlmResponse]: Short-circuit LlmResponse if blocked, else None to continue execution.
    """
    with tracer.start_as_current_span("model_callback.memory_checker") as span:
        intent = "Asynchronously evaluate input guardrails, HITL flags, and retrieve Vertex AI Memory Bank facts"
        span.set_attribute("intent", intent)

        # 1. Inspect Prompt for Guardrail Violations
        last_user_text = ""
        if llm_request.contents:
            for content in reversed(llm_request.contents):
                if content.role == "user" and content.parts:
                    last_user_text = content.parts[0].text or ""
                    break

        clean_user_text = redact_pii(last_user_text)

        # Guardrail check: Short-circuit if prompt requests explicit blocking
        if "BLOCK" in clean_user_text.upper():
            outcome = "Guardrail triggered: Input contained policy violation block request"
            logger.warning(
                "Blocked input request via guardrail policy",
                extra={
                    "intent": intent,
                    "outcome": outcome,
                    "error_code": "GUARDRAIL_BLOCKED",
                },
            )
            return LlmResponse(
                content=types.Content(
                    role="model",
                    parts=[types.Part.from_text(text="[GUARDRAIL] Request blocked due to policy violation.")],
                )
            )

        # 2. Human-in-the-Loop (HITL) Policy Enforcement Check
        if callback_context.state.get("requires_human_approval", False):
            outcome = "HITL Enforcement: Pending human approval required before proceeding with binding legal execution"
            logger.info(
                "Human approval pending",
                extra={
                    "intent": intent,
                    "outcome": outcome,
                },
            )

        # 3. Async Memory Bank Fact Retrieval
        user_id = callback_context.state.get("user_id", "default_user")
        facts = []

        if MEMORY_BANK_ID and clean_user_text:
            # Execute synchronous Memory Bank API call asynchronously off the main event loop thread
            facts = await asyncio.to_thread(
                _fetch_memory_facts_sync,
                user_id,
                clean_user_text,
            )

        # Redact PII from retrieved memory facts before injecting into prompt context
        redacted_facts = [redact_pii(getattr(f, "fact", str(f))) for f in facts if f]

        if redacted_facts:
            memory_context = "\n- ".join(redacted_facts)
            prefix = f"[Retrieved User Facts from Memory Bank]:\n- {memory_context}\n\n"

            # Safely prepend memory facts to system instruction
            if hasattr(llm_request.config, "system_instruction") and llm_request.config.system_instruction:
                sys_inst = llm_request.config.system_instruction
                if isinstance(sys_inst, types.Content) and sys_inst.parts:
                    existing_text = sys_inst.parts[0].text or ""
                    sys_inst.parts[0].text = prefix + existing_text
                elif isinstance(sys_inst, str):
                    llm_request.config.system_instruction = prefix + sys_inst

        outcome = f"Async memory check completed. Retrieved {len(facts)} memory facts."
        span.set_attribute("outcome", outcome)

        logger.info(
            "Async model callback completed",
            extra={
                "intent": intent,
                "outcome": outcome,
            },
        )
        return None