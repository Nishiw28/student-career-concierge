# Student/Career Concierge

Personalized study planner and job application tracker helping students manage deadlines and prepare for interviews securely.

## Prerequisites

- **Python 3.11+**
- **uv** (Python package manager)
- **Gemini API Key** from [Google AI Studio](https://aistudio.google.com/apikey)

## Quick Start

```bash
git clone <repo-url>
cd student-career-concierge
cp .env.example .env   # add your GOOGLE_API_KEY
make install
make playground        # opens UI at http://localhost:18081
```

---

## Architecture

The Student/Career Concierge utilizes the ADK 2.0 Workflow graph for structured execution flow:

```mermaid
graph TD
    START[User Input] --> SC[Security Checkpoint]
    SC -- safe --> ORCH[Orchestrator Agent]
    SC -- unsafe --> SA[Security Alert]
    ORCH --> HC[Human Confirmation Node]
    HC -- approved --> SD[Save Data via MCP Tools]
    HC -- denied/bypass --> FR[Final Response]
    SD --> FR
    SA --> FR
    
    subgraph MCP Server
        SD -.-> save_study_plan
        SD -.-> add_job_application
    end
    
    subgraph Sub-Agents
        ORCH -.-> |AgentTool| study_planner[Study Planner Agent]
        ORCH -.-> |AgentTool| career_tracker[Career Tracker Agent]
    end
```

---

## How to Run

- **Interactive Playground (Web UI):**
  - **Windows (PowerShell):**
    ```powershell
    uv run adk web app --host 127.0.0.1 --port 18081 --reload_agents
    ```
  - **macOS / Linux:**
    ```bash
    make playground
    ```
- **Local Web Server (FastAPI):**
  ```bash
  make run
  ```

---

## Sample Test Cases

### Test Case 1: Job Application Tracking & HITL Confirmation
- **Input:** `"I want to add a job application: Software Engineer role at Google with a deadline of July 20."`
- **Expected Flow:**
  - Security Checkpoint verifies the query is safe.
  - Orchestrator delegates to `career_tracker`.
  - Orchestrator flags a write action, setting `needs_confirmation=True`.
  - Workflow pauses and prompts user for approval.
  - Resume the flow with `"Yes"`.
- **Check:** User sees the confirmation message that the job application at Google has been stored in the database.

### Test Case 2: Personalized Study Planning
- **Input:** `"Create a study plan for my Chemistry exam on July 15."`
- **Expected Flow:**
  - Security Checkpoint verifies the query is safe.
  - Orchestrator delegates to `study_planner`.
  - `study_planner` identifies the date (`2026-07-15`) and constructs a daily study guide.
- **Check:** User sees a friendly daily study breakdown leading up to July 15.

### Test Case 3: Security & PII Redaction
- **Input:** `"My email is student123@gmail.com and my phone number is +1 (555) 0199. Can you help me study?"`
- **Expected Flow:**
  - Security Checkpoint intercept.
  - PII patterns are replaced with `[REDACTED_EMAIL]` and `[REDACTED_PHONE]`.
  - The clean redacted query is processed by the Orchestrator.
- **Check:** In the logs/terminal, the raw email/phone are never processed by the LLM. The agent replies without repeating raw PII.

---

## Troubleshooting

1. **Error: Uvicorn bind error (Errno 10048)**
   - *Cause:* Another server process is already running on port 18081 or 8090.
   - *Fix (Windows PowerShell):* Run `Get-Process -Id (Get-NetTCPConnection -LocalPort 18081, 8090 -ErrorAction SilentlyContinue).OwningProcess | Stop-Process -Force`
2. **Error: 404 Model Not Found**
   - *Cause:* A retired model is being accessed (e.g. `gemini-1.5-flash`).
   - *Fix:* Verify `.env` contains `GEMINI_MODEL=gemini-2.5-flash` or `gemini-2.5-flash-lite`.
3. **Error: "no agents found" or "Got unexpected extra arguments"**
   - *Cause:* Running `adk web` from the wrong folder or passing incorrect directory names.
   - *Fix:* Ensure you are inside the `student-career-concierge/` folder and specify `app` (not wildcard `*` or general `app/agent.py`).

---

## Assets
- ![Workflow Diagram](assets/architecture_diagram.png)
- ![Cover Banner](assets/cover_page_banner.png)

---

## Demo Script
Refer to [DEMO_SCRIPT.txt](DEMO_SCRIPT.txt) for a complete spoken walkthrough script.

---

## Push to GitHub

1. Create a new repo at https://github.com/new
   - Name: student-career-concierge
   - Visibility: Public or Private
   - Do NOT initialize with README (you already have one)

2. In your terminal, navigate into your project folder:
   cd student-career-concierge
   git init
   git add .
   git commit -m "Initial commit: student-career-concierge ADK agent"
   git branch -M main
   git remote add origin https://github.com/<your-username>/student-career-concierge.git
   git push -u origin main

3. Verify .gitignore includes:
   .env          ← your API key — must NEVER be pushed
   .venv/
   __pycache__/
   *.pyc
   .adk/

⚠ NEVER push .env to GitHub. Your API key will be exposed publicly.
