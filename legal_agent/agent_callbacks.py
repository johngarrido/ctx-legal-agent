"""Agent callbacks for initializing and maintaining session state."""

import logging
from typing import Optional

from google.adk.agents.callback_context import CallbackContext
from google.genai import types

logger = logging.getLogger(__name__)


def state_init(callback_context: CallbackContext) -> Optional[types.Content]:
    """Initializes default user session state if not already set.

    Args:
        callback_context: ADK callback context holding session state.

    Returns:
        None or Content to override agent response.
    """
    logger.info("[Callback] Entering state_init Agent Callback")
    current_state = callback_context.state
    interactive_state = current_state.to_dict()

    if interactive_state.get("user_name") is None:
        logger.info("[Callback] Initializing new session state context")
        default_context = {
            "user_id": "garrido",
            "user_name": "João Garrido",
            "user_tier": "Premium",
            "finished_first_interaction": False,
        }

        for key, value in default_context.items():
            current_state[key] = value

        return None

    current_state["first_interaction"] = False
    logger.info("[Callback] Session state already initialized for user_id='%s'", interactive_state.get("user_id"))
    return None