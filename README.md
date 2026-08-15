# 🏛️ Legal Expert Agent with Vertex AI Memory Bank

This repository contains a production-ready **Legal Expert Agent** (`legal_expert`) built with the **Google Agent Development Kit (ADK)** and integrated with **Vertex AI Agent Engine (Memory Bank)**.

The agent retains persistent, structured memories across conversation turns and sessions per user scope. It uses long-term memory to personalize system instructions, greet users dynamically, and reference past legal topics (precedents, statutes, case history).

---

## 🏛️ Architecture & Memory Pipeline

```mermaid
graph TD
    A[User Conversations 💬] -->|1. Generate Memories| B[Vertex AI Memory Bank 🧠]
    B -->|2. Retain Facts by scope: user_id| B
    
    C[Google ADK Agent 🤖] -->|3. before_agent_callback| D[state_init: Define State ⚙️]
    D -->|4. before_model_callback| E[memory_checker: Query Memory Bank 🔍]
    B -->|5. Retrieve Facts| E
    E -->|6. Inject context & facts| F[Gemini LLM 💫]
    F -->|7. Tailored & Cordial Response| G[User 👤]
```

### Key Components

1. **Vertex AI Memory Bank (Agent Engine) 🧠**
   - Manages user long-term memories using semantic vector embeddings (`gemini-embedding-001` or Vertex AI vector index).
   - Groups memories by user scope (`user_id`) for secure data isolation.
   - Supports configurable retrieval (`top_k`).

2. **Google ADK Legal Agent (`legal_agent`) 🤖**
   - **`state_init` (`before_agent_callback`)**: Initializes session state (`user_id`, `user_name`, `user_tier`).
   - **`memory_checker` (`before_model_callback`)**: Queries Memory Bank before model generation, injects relevant past facts into the system instruction, and enforces guardrails.
   - **Legal Tools (`legal_agent/tools.py`)**: Built-in tools for legal precedent search and statute summaries.

---

## 📂 Project Directory Structure

```bash
.
├── legal_agent/
│   ├── __init__.py                # Package initializer
│   ├── agent.py                   # Root LlmAgent definition and callbacks
│   ├── agent_callbacks.py         # state_init callback (session state management)
│   ├── model_callbacks.py         # memory_checker callback (Memory Bank & guardrails)
│   └── tools.py                   # Production tools (precedent search, statute lookup)
├── eval/
│   ├── dataset.jsonl              # Synthetic evaluation dataset
│   └── config.yaml                # Eval criteria and metrics configuration
├── tests/
│   ├── test_agent_callbacks.py    # State callback unit tests
│   ├── test_model_callbacks.py    # Memory checker callback unit tests
│   └── test_tools.py              # Legal tools unit tests
├── .github/
│   └── workflows/
│       └── ci.yml                 # GitHub Actions CI/CD pipeline
├── agents-cli-manifest.yaml       # Google Agents CLI manifest
├── Dockerfile                     # Container deployment image
├── pyproject.toml                 # Project metadata and dependencies
├── requirements.txt               # Dependency requirements
└── .env.example                   # Environment configuration template
```

---

## ⚙️ Environment Setup & Installation

### 1. Dependency Setup (using `uv` ⚡)

```bash
# 1. Create and activate virtual environment
uv venv .venv
source .venv/bin/activate

# 2. Install dependencies
uv pip install -r requirements.txt
```

### 2. Google Cloud Authentication

```bash
gcloud auth login
gcloud config set project YOUR_GCP_PROJECT_ID
gcloud auth application-default login
```

### 3. Environment Configuration

Copy `.env.example` to `.env` (or `legal_agent/.env`) and update the values:
```env
GOOGLE_CLOUD_PROJECT="YOUR_GCP_PROJECT_ID"
GOOGLE_CLOUD_LOCATION="global"
GOOGLE_GENAI_USE_VERTEXAI="TRUE"
MEMORY_BANK_LOCATION="us-central1"
MEMORY_BANK_ID="YOUR_REASONING_ENGINE_ID"
MEMORY_BANK_TOP_K="3"
```

---

## 🚀 Running & Testing

### Run Agent locally with `agents-cli`
```bash
agents-cli run "What legal precedents apply to breach of contract in sales?"
```

### Run Python Unit Tests
```bash
uv run pytest tests/
```

### Code Formatting & Linting
```bash
uv run ruff check legal_agent/ tests/
```

### Run Evaluation Suite
```bash
agents-cli eval generate --dataset eval/dataset.jsonl --output eval/results.jsonl
```

---

## 🛡️ CI/CD & Production Deployment

This project includes a fully automated GitHub Actions workflow (`.github/workflows/ci.yml`) that runs on every pull request and push to `main`:
- Lints code with `ruff`
- Runs unit tests with `pytest`
- Validates evaluation datasets and project structure

To containerize for Cloud Run or Vertex AI Agent Runtime:
```bash
docker build -t legal-agent:latest .
```
