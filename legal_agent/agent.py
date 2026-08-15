"""Multi-agent orchestrator definition using gemini-2.5-flash default (configurable via AGENT_MODEL_NAME), dynamically loading ADK L3 skills from skills/ directory."""

import os
import glob
from dotenv import load_dotenv

from google.adk.agents import LlmAgent
from .agent_callbacks import state_init
from .model_callbacks import memory_checker
from .tools import (
    lookup_statute_details,
    perform_due_diligence_audit,
    search_legal_precedents,
)

dotenv_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env")
load_dotenv(dotenv_path=dotenv_path)

# Default model requirement: gemini-2.5-flash (configurable via AGENT_MODEL_NAME env var)
MODEL_NAME = os.getenv("AGENT_MODEL_NAME", "gemini-2.5-flash")

# Dynamically locate and load all ADK SKILL.md instructions from skills/ directory
ROOT_SKILLS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills")
skill_files = glob.glob(os.path.join(ROOT_SKILLS_DIR, "**", "SKILL.md"), recursive=True)

loaded_skills_instructions = []
for sf in skill_files:
    try:
        with open(sf, "r", encoding="utf-8") as f:
            loaded_skills_instructions.append(f.read())
    except Exception:
        pass

DUE_DILIGENCE_SKILL_INSTRUCTION = "\n\n".join(loaded_skills_instructions)

# -----------------------------------------------------------------------------
# 1. Specialized Sub-Agent: Legal Due Diligence Agent with ADK L3 Skill Integration
# -----------------------------------------------------------------------------
due_diligence_agent = LlmAgent(
    name="due_diligence_agent",
    description="Specialized legal due diligence sub-agent for corporate contract audits, liability risk assessment, and statutory compliance reviews.",
    model=MODEL_NAME,
    instruction=f"""
    You are a specialized Legal Due Diligence Agent equipped with the Legal Due Diligence & Risk Audit Skill.
    Your objective is to conduct thorough legal audits, review corporate contracts for liability risks, verify regulatory compliance, and recommend risk mitigation clauses.

    === ADK L3 SKILL GUIDELINES ===
    {DUE_DILIGENCE_SKILL_INSTRUCTION}
    """,
    tools=[perform_due_diligence_audit, search_legal_precedents, lookup_statute_details],
)

# -----------------------------------------------------------------------------
# 2. Root Orchestrator Agent: Legal Expert Orchestrator
# -----------------------------------------------------------------------------
root_agent = LlmAgent(
    name="legal_expert",
    description="Root Legal Expert Orchestrator agent specializing in jurisprudence, statutory analysis, and delegating contract audits to the Due Diligence Agent.",
    model=MODEL_NAME,
    instruction="""
    You are a distinguished Legal Expert Orchestrator Agent.
    Your objective is to assist users with legal questions, statutory interpretations, legal precedent inquiries, and coordinate legal due diligence.

    Guidelines:
    - Maintain a professional, cordial, and objective tone at all times.
    - Utilize available tools (search_legal_precedents, lookup_statute_details) for general statutory and precedent inquiries.
    - Delegate complex corporate contract audits, M&A reviews, or liability risk assessments to your specialized sub-agent (due_diligence_agent).
    - Provide clear summaries with citations when referencing legal precedents or statutory codes.
    """,
    tools=[search_legal_precedents, lookup_statute_details],
    sub_agents=[due_diligence_agent],
    before_agent_callback=state_init,
    before_model_callback=memory_checker,
)