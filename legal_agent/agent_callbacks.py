"""Agent lifecycle callbacks with async execution, structured JSON logging, PII redaction, and OpenTelemetry tracing."""

from google.adk.agents.callback_context import CallbackContext
from .telemetry import get_tracer, logger, redact_pii

tracer = get_tracer()


async def state_init(callback_context: CallbackContext) -> None:
    """Asynchronously initializes agent state before the agent turn begins.

    Args:
        callback_context: Context object providing access to state and metadata.
    """
    with tracer.start_as_current_span("agent_callback.state_init") as span:
        intent = "Initialize agent state and session turn counter"
        span.set_attribute("intent", intent)

        try:
            # 1. Initialize core state flags if not present
            if "turns_count" not in callback_context.state:
                callback_context.state["turns_count"] = 0

            callback_context.state["turns_count"] += 1
            turns = callback_context.state["turns_count"]

            if "session_status" not in callback_context.state:
                callback_context.state["session_status"] = "active"

            if "requires_human_approval" not in callback_context.state:
                callback_context.state["requires_human_approval"] = False

            # Redact user state values if present
            if "user_name" in callback_context.state:
                callback_context.state["user_name"] = redact_pii(callback_context.state["user_name"])

            outcome = f"State initialized successfully. Turn count: {turns}, status: {callback_context.state['session_status']}"
            span.set_attribute("outcome", outcome)

            logger.info(
                "Agent turn state initialized",
                extra={
                    "intent": intent,
                    "outcome": outcome,
                    "agent_name": getattr(callback_context, "agent_name", "legal_expert"),
                },
            )

        except Exception as e:
            error_msg = f"Failed to initialize state in callback: {str(e)}"
            logger.error(
                error_msg,
                extra={
                    "intent": intent,
                    "outcome": error_msg,
                    "error_code": "STATE_INIT_ERROR",
                },
            )