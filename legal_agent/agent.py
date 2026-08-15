"""Root Legal Expert LlmAgent definition."""

import os
from dotenv import load_dotenv

from google.adk.agents import LlmAgent
from .agent_callbacks import state_init
from .model_callbacks import memory_checker
from .tools import lookup_statute_details, search_legal_precedents

dotenv_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env")
load_dotenv(dotenv_path=dotenv_path)

# Root Legal Expert Agent Definition
root_agent = LlmAgent(
    name="legal_expert",
    description="Legal Expert Agent specializing in jurisprudence, contract law, and statutory analysis.",
    model="gemini-2.5-flash",
    instruction="""
    You are a distinguished legal expert agent.
    Your objective is to assist users with legal questions, statutory interpretations, and legal precedent inquiries.
    
    Guidelines:
    - Maintain a professional, cordial, and objective tone at all times.
    - Utilize available legal tools to search for relevant precedents and statutory codes when appropriate.
    - Provide clear summaries with citations when referencing legal precedents or statutes.
    """,
    tools=[search_legal_precedents, lookup_statute_details],
    before_agent_callback=state_init,
    before_model_callback=memory_checker,
)