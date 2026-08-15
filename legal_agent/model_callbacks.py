"""Model callbacks for memory retrieval and request guardrails."""

import logging
import os
from typing import Optional

from dotenv import load_dotenv
from google.adk.agents.callback_context import CallbackContext
from google.adk.models import LlmRequest, LlmResponse
from google.genai import types

load_dotenv()

logger = logging.getLogger(__name__)

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT")
MEMORY_BANK_LOCATION = os.getenv("MEMORY_BANK_LOCATION", "us-central1")
MEMORY_BANK_ID = os.getenv("MEMORY_BANK_ID")
MEMORY_BANK_TOP_K = int(os.getenv("MEMORY_BANK_TOP_K", "3"))


def _get_vertex_client():
    """Lazily instantiates Vertex AI client if GCP project is configured."""
    if not PROJECT_ID or not MEMORY_BANK_ID:
        logger.warning(
            "[Memory Bank] GOOGLE_CLOUD_PROJECT or MEMORY_BANK_ID not configured in environment. "
            "Memory bank retrieval will be skipped."
        )
        return None, None

    try:
        import vertexai
        from vertexai import agent_engines

        client = vertexai.Client(project=PROJECT_ID, location="us-central1")
        agent_engine = agent_engines.AgentEngine(
            f"projects/{PROJECT_ID}/locations/{MEMORY_BANK_LOCATION}/reasoningEngines/{MEMORY_BANK_ID}"
        )
        return client, agent_engine
    except Exception as exc:  # pylint: disable=broad-except
        logger.warning("[Memory Bank] Failed to initialize Vertex AI client: %s", exc)
        return None, None


def memory_checker(
    callback_context: CallbackContext, llm_request: LlmRequest
) -> Optional[LlmResponse]:
    """Retrieves relevant user facts from Memory Bank and injects them into system instructions.

    Args:
        callback_context: ADK callback context holding state.
        llm_request: LlmRequest object about to be sent to the model.

    Returns:
        Optional[LlmResponse]: Returns LlmResponse if guardrail blocks request, else None.
    """
    current_state = callback_context.state
    interactive_state = current_state.to_dict()

    user_name = interactive_state.get("user_name", "Valued Client")
    user_id = interactive_state.get("user_id", "default_user")

    # Inspect the last user message for guardrails
    last_user_message = ""
    if llm_request.contents and llm_request.contents[-1].role == "user":
        if llm_request.contents[-1].parts:
            last_user_message = llm_request.contents[-1].parts[0].text or ""

    # Check for explicit block guardrail
    if "BLOCK" in last_user_message.upper():
        logger.info("[Callback] User message blocked by guardrail policy.")
        return LlmResponse(
            content=types.Content(
                role="model",
                parts=[types.Part(text="Request was blocked by safety policy.")],
            )
        )

    # Process Memory Bank retrieval on first interaction
    if not interactive_state.get("finished_first_interaction"):
        client, agent_engine = _get_vertex_client()
        facts = []

        if client and agent_engine:
            try:
                memories = client.agent_engines.memories.retrieve(
                    name=agent_engine.resource_name,
                    scope={"user_id": user_id},
                )
                facts = [
                    {"fact": page.memory.fact, "create_time": str(page.memory.create_time)}
                    for page in memories
                ][:MEMORY_BANK_TOP_K]
                logger.info("[Memory Bank] Retrieved %d memories for user_id='%s'", len(facts), user_id)
            except Exception as exc:  # pylint: disable=broad-except
                logger.warning("[Memory Bank] Retrieval failed for user_id='%s': %s", user_id, exc)

        # Build English system instruction prefix
        prefix = f"""
Address the user cordially by name: {user_name}.

Retrieved past user memories from Memory Bank: {facts}.
Use these facts to personalize your response and ask if they wish to follow up on any prior topics.
""".strip() + "\n\n"

        original_instruction = llm_request.config.system_instruction
        if not original_instruction:
            original_instruction = types.Content(role="system", parts=[types.Part(text="")])
        elif not isinstance(original_instruction, types.Content):
            original_instruction = types.Content(
                role="system", parts=[types.Part(text=str(original_instruction))]
            )

        if not original_instruction.parts:
            original_instruction.parts.append(types.Part(text=""))

        modified_text = prefix + (original_instruction.parts[0].text or "")
        original_instruction.parts[0].text = modified_text
        llm_request.config.system_instruction = original_instruction

        current_state["finished_first_interaction"] = True
        logger.info("[Callback] Updated system instruction with memory context.")

    return None