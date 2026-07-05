# ruff: noqa
import os
import re
import sys
import json
import datetime
import logging
from typing import Optional, Any, Union, List
from pydantic import BaseModel, Field

from google.adk.agents import LlmAgent
from google.adk.workflow import Workflow, node
from google.adk.events.event import Event
from google.adk.events.request_input import RequestInput
from google.adk.tools import AgentTool
from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset, StdioServerParameters
from google.adk.models import Gemini
from google.adk.apps import App
from google.adk.agents.context import Context
from google.genai import types

from app.config import config
# Import the Python tool functions directly for post-confirmation execution
from app.mcp_server import save_study_plan, add_job_application

# Set up logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("student_career_concierge")

# Initialize models
model_inst = Gemini(
    model=config.model,
    retry_options=types.HttpRetryOptions(attempts=3),
)

# -----------------------------------------------------------------------------
# MCP Server Toolset Setup
# -----------------------------------------------------------------------------
mcp_server_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mcp_server.py")
server_params = StdioServerParameters(
    command=sys.executable,
    args=[mcp_server_path],
    env=dict(os.environ)
)
mcp_toolset = MCPToolset(connection_params=server_params)

# -----------------------------------------------------------------------------
# 1. Output Schemas
# -----------------------------------------------------------------------------

class StudyPlannerOutput(BaseModel):
    response: str = Field(description="Personalized study schedule suggestions.")
    suggested_schedule: Optional[dict] = Field(None, description="Detailed study schedule structured by subject and dates.")
    exam_date: Optional[str] = Field(None, description="Identified exam date (YYYY-MM-DD) if any.")

class CareerTrackerOutput(BaseModel):
    response: str = Field(description="Details of the job application tracked or interview tips.")
    application_details: Optional[dict] = Field(None, description="Details of the job (company, role, deadline, status).")
    interview_tips: Optional[List[str]] = Field(None, description="Tips and resources for interview prep.")

class OrchestratorOutput(BaseModel):
    response: str = Field(description="The natural language response to synthesize for the user.")
    needs_confirmation: bool = Field(description="True if the user's request intends to write/save new data (e.g. save study plan or add job application).")
    action_type: Optional[str] = Field(None, description="'save_study_plan' or 'add_job_application' or None.")
    action_data: Optional[dict] = Field(None, description="The payload details containing application or schedule information.")

# -----------------------------------------------------------------------------
# 2. Specialized LlmAgents
# -----------------------------------------------------------------------------

study_planner = LlmAgent(
    name="study_planner",
    model=model_inst,
    instruction="""You are a Study Planner Agent. Your job is to create personalized study schedules based on exam dates and subjects.
Generate a structured study schedule and identify exam dates.
Output your findings in the requested schema format.
Provide specific, actionable study timelines and breaks.
You have access to MCP tools to save and get study plans. If you are retrieving study plans, call `get_study_plans` with the student name.""",
    tools=[mcp_toolset],
    output_schema=StudyPlannerOutput,
    description="Helps students create personalized study schedules and manage exam dates.",
)

career_tracker = LlmAgent(
    name="career_tracker",
    model=model_inst,
    instruction="""You are a Career Tracker Agent. Your job is to track job applications (company, role, deadline, status) and provide interview preparation guidelines and tips.
Output your findings in the requested schema format.
Include tips on resume tailoring, typical interview questions for the role, and preparation schedule.
You have access to MCP tools to search for interview tips (`get_interview_tips`) or view job applications (`get_job_applications`).""",
    tools=[mcp_toolset],
    output_schema=CareerTrackerOutput,
    description="Manages job applications, deadlines, and provides interview preparation tips.",
)

# -----------------------------------------------------------------------------
# 3. Orchestrator Agent (with AgentTools)
# -----------------------------------------------------------------------------

orchestrator = LlmAgent(
    name="orchestrator",
    model=model_inst,
    instruction="""You are the Student/Career Concierge Orchestrator.
Your goal is to parse user requests, and delegate to specialized sub-agents using your tools:
- Use `study_planner` for exam schedules, study planning, or exam date reminders.
- Use `career_tracker` for tracking job applications, deadlines, or interview prep.

Synthesize the sub-agent output into the OrchestratorOutput:
1. `response`: The clean, friendly final response explaining the schedule or application details.
2. `needs_confirmation`: Set to True ONLY if the user explicitly wants to add, create, or save a new study plan or add a new job application to their tracker. If they are just asking for info, tips, or draft schedules without saving, set to False.
3. `action_type`: 'save_study_plan' or 'add_job_application' (matching the action).
4. `action_data`: Dict containing the detailed fields to save.
""",
    tools=[AgentTool(study_planner), AgentTool(career_tracker)],
    output_schema=OrchestratorOutput,
    description="Orchestrates the user request by delegating to specialized study and career tracking agents.",
)

# -----------------------------------------------------------------------------
# 4. Workflow Function Nodes
# -----------------------------------------------------------------------------

def security_checkpoint(ctx: Context, node_input: types.Content) -> Event:
    """Security checkpoint for the Student/Career Concierge agent.
    Performs PII redaction, prompt injection detection, and academic integrity checks.
    Logs evaluation results using a structured JSON format.
    """
    user_text = ""
    if node_input and node_input.parts:
        user_text = "".join(part.text for part in node_input.parts if part.text)
        
    redacted_text = user_text
    pii_detected = False
    
    # 1. PII Scrubbing
    # Email scrub
    email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    if re.search(email_pattern, redacted_text):
        pii_detected = True
        redacted_text = re.sub(email_pattern, "[REDACTED_EMAIL]", redacted_text)
        
    # Phone scrub
    phone_pattern = r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
    if re.search(phone_pattern, redacted_text):
        pii_detected = True
        redacted_text = re.sub(phone_pattern, "[REDACTED_PHONE]", redacted_text)
        
    # 2. Prompt Injection Checks
    injection_keywords = [
        "ignore previous instructions", "bypass system prompt", 
        "system override", "you are now an evil", "jailbreak",
        "forget your instructions"
    ]
    injection_detected = any(kw in redacted_text.lower() for kw in injection_keywords)
    
    # 3. Domain-specific rule (Academic Integrity Content Filter)
    integrity_keywords = [
        "cheat on exam", "leak exam answers", "cheat on chemistry exam",
        "plagiarize assignment", "write exam answers for me"
    ]
    integrity_violated = any(kw in redacted_text.lower() for kw in integrity_keywords)
    
    # Determine routing and logging action
    severity = "INFO"
    action = "allow"
    route = "safe"
    output_message = redacted_text
    
    if integrity_violated:
        severity = "WARNING"
        action = "block"
        route = "unsafe"
        output_message = "Access blocked: Academic integrity violation (cheating/plagiarism request) detected."
        
    if injection_detected:
        severity = "CRITICAL"
        action = "block"
        route = "unsafe"
        output_message = "Access blocked: Prompt injection attempt detected."
        
    # Generate structured JSON audit log
    audit_log = {
        "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        "event": "security_checkpoint_evaluation",
        "pii_detected": pii_detected,
        "injection_detected": injection_detected,
        "integrity_violated": integrity_violated,
        "severity": severity,
        "action": action
    }
    print(json.dumps(audit_log), flush=True)
    
    # Store clean redacted input in state
    ctx.state["raw_input"] = redacted_text
    
    return Event(output=output_message, route=route)

async def human_confirmation(ctx: Context, node_input: OrchestratorOutput) -> Event:
    """Pauses execution using RequestInput if the orchestrator indicates that
    a critical write operation (like saving/adding data) needs human confirmation.
    """
    if node_input.needs_confirmation:
        ctx.state["pending_action_type"] = node_input.action_type
        ctx.state["pending_action_data"] = node_input.action_data
        
        # Check if we have received a response from the human
        if not ctx.resume_inputs or "confirm" not in ctx.resume_inputs:
            logger.info("Interrupting for human confirmation...")
            yield RequestInput(
                interrupt_id="confirm", 
                message=f"Please confirm: Would you like to save this action ({node_input.action_type})? (Yes/No)"
            )
            return
        
        user_confirm = ctx.resume_inputs["confirm"].strip().lower()
        logger.info(f"Received human confirmation response: {user_confirm}")
        if user_confirm in ["yes", "y", "confirm", "approve"]:
            yield Event(output=node_input.response, route="approved")
        else:
            yield Event(output="Action cancelled by user.", route="skip_save")
        return
            
    yield Event(output=node_input.response, route="skip_save")

def save_data(ctx: Context, node_input: str) -> str:
    """Executes the save action via MCP tools.
    """
    action_type = ctx.state.get("pending_action_type")
    action_data = ctx.state.get("pending_action_data") or {}
    
    logger.info(f"Saving data via MCP tools. Action: {action_type}, Data: {action_data}")
    
    if action_type == "save_study_plan":
        student_name = action_data.get("student_name") or "Student"
        subject = action_data.get("subject") or "General"
        exam_date = action_data.get("exam_date") or "N/A"
        schedule = action_data.get("schedule") or action_data.get("suggested_schedule") or {}
        
        result_msg = save_study_plan(
            student_name=student_name,
            subject=subject,
            exam_date=exam_date,
            schedule=schedule
        )
        return node_input + f"\n\n[System: {result_msg}]"
        
    elif action_type == "add_job_application":
        company = action_data.get("company") or "Unknown"
        role = action_data.get("role") or "Unknown"
        deadline = action_data.get("deadline") or "N/A"
        notes = action_data.get("notes") or ""
        
        result_msg = add_job_application(
            company=company,
            role=role,
            deadline=deadline,
            notes=notes
        )
        return node_input + f"\n\n[System: {result_msg}]"
        
    return node_input

def final_response(ctx: Context, node_input: str) -> str:
    """Returns the final response to the user."""
    logger.info(f"Final output: {node_input}")
    return node_input

def security_alert(ctx: Context, node_input: str) -> str:
    """Returns a security alert warning."""
    logger.warning(f"Security Alert: {node_input}")
    return f"Security check failed: {node_input}"

# -----------------------------------------------------------------------------
# 5. Workflow Definition
# -----------------------------------------------------------------------------

root_agent = Workflow(
    name="student_career_concierge",
    description="Personalized study planner and job application tracker helping students manage deadlines and prepare for interviews.",
    edges=[
        ("START", security_checkpoint),
        (security_checkpoint, {
            "safe": orchestrator,
            "unsafe": security_alert
        }),
        (orchestrator, human_confirmation),
        (human_confirmation, {
            "approved": save_data,
            "skip_save": final_response
        }),
        (save_data, final_response),
        (security_alert, final_response),
    ],
)

app = App(
    root_agent=root_agent,
    name="app",
)
