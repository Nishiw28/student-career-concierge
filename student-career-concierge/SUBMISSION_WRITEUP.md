# Submission Write-Up: Student/Career Concierge

## Problem Statement
Students and job-seekers face severe cognitive overload when trying to manage academic deadlines alongside job search tracks.
They need a personalized, centralized assistant that can:
1. Parse exam schedules and break them down into actionable day-by-day study sessions.
2. Track job applications, deadlines, and provide targeted, role-specific interview prep guidance.
3. Keep their sensitive personal information (such as personal emails, phone numbers, or private details) secure from downstream LLMs, and block academic cheating attempts.

The **Student/Career Concierge** addresses this need by providing a secure, multi-agent assistant equipped with local tools and human-in-the-loop validation gates.

---

## Solution Architecture

The agent is designed using a graph-based workflow layout. The user input flows sequentially through safety, classification, routing, confirmation, and storage steps:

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

## Concepts Used

1. **ADK Workflow (ADK 2.0 Graph API):** Implemented in [agent.py](file:///c:/Users/sujni/Nishi/student-career-concierge/app/agent.py). It models the multi-step conversation flow as nodes and edges.
2. **LlmAgent:** Implemented in [agent.py](file:///c:/Users/sujni/Nishi/student-career-concierge/app/agent.py) with schemas (`StudyPlannerOutput`, `CareerTrackerOutput`, `OrchestratorOutput`) to ensure structured data generation.
3. **AgentTool:** Wires `study_planner` and `career_tracker` as tools on the `orchestrator` agent in [agent.py](file:///c:/Users/sujni/Nishi/student-career-concierge/app/agent.py) for seamless sub-agent delegation.
4. **MCP Server:** Implemented in [mcp_server.py](file:///c:/Users/sujni/Nishi/student-career-concierge/app/mcp_server.py) using the Model Context Protocol SDK.
5. **Security Checkpoint:** Implemented as a function node `security_checkpoint()` in [agent.py](file:///c:/Users/sujni/Nishi/student-career-concierge/app/agent.py) for filtering, logging, and scrubbing.
6. **Agents CLI:** Scaffolding setup via `agents-cli scaffold create` and verification using local playground.

---

## Security Design

To build a trusted student companion, the following security controls are implemented inside `security_checkpoint()`:
- **PII Scrubbing:** Detects and redacts emails and phone numbers from raw user input, preventing exposure to external model providers.
- **Prompt Injection Defense:** Blocks attempts to override the system prompts or jailbreak the sub-agents by routing matching strings to a terminal `SECURITY_EVENT`.
- **Academic Integrity Check:** Blocks prompts attempting to cheat on exams, get direct answers to chemistry tests, or plagiarize content.
- **Structured Audit Logging:** Every input evaluation publishes a structured JSON log indicating safety flags, severity levels (`INFO`/`WARNING`/`CRITICAL`), and policy enforcement choices.

---

## MCP Server Design

The Model Context Protocol (MCP) server in [mcp_server.py](file:///c:/Users/sujni/Nishi/student-career-concierge/app/mcp_server.py) exposes five domain-specific tools:
1. `save_study_plan`: Persists student's structured study schedules.
2. `get_study_plans`: Retrieves previous study guides.
3. `add_job_application`: Tracks applications (company, role, deadline).
4. `get_job_applications`: Lists currently tracked roles.
5. `get_interview_tips`: Returns customized tips and behavioral/technical preparation questions for Software Engineer, Product Manager, or Data Analyst roles.

---

## Human-in-the-Loop (HITL) Flow

A robust confirmation workflow is integrated using ADK's `RequestInput` yield pattern:
- **Triggers:** Any write operation, such as committing a new study schedule or tracking a new job application.
- **Workflow:**
  1. The Orchestrator sets `needs_confirmation = True`.
  2. The workflow node `human_confirmation()` intercepts the flow, stores pending data in `ctx.state`, and yields `RequestInput` asking the user for confirmation.
  3. The execution pauses, waiting for user response.
  4. Once resumed, the user's answer is evaluated; only a positive reply (`Yes`) allows the workflow to proceed to `save_data` and execute the MCP server database tools.

---

## Demo Walkthrough

The demo follows three core user interactions:
1. **Adding a Job Application (HITL):** The user asks to track a job. The agent asks for confirmation. The user approves, and the application is persisted.
2. **Creating a Study Schedule:** The student inputs exam date and receives a daily prep schedule.
3. **PII and Integrity Checks:** Submitting personal contact info leads to automated redaction, and attempting cheating prompts gets blocked with a safety warning.

---

## Impact / Value Statement
The **Student/Career Concierge** brings peace of mind to students managing academic workloads and job searches.
- **Time Saved:** Instantly creates step-by-step study plans, eliminating setup hesitation.
- **Improved Success Rate:** Tailors interview preparation based on the target role details.
- **Absolute Privacy:** Guarantees that personal contact data is scrubbed, and blocks academic dishonesty to protect the student's integrity.
