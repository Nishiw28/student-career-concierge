import json
import logging
from typing import Dict, List, Optional
from mcp.server.fastmcp import FastMCP

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("student-career-mcp-server")

# Initialize FastMCP Server
mcp = FastMCP("student_career_server")

# Simulated database/storage
STUDY_PLANS: Dict[str, Dict] = {}
JOB_APPLICATIONS: List[Dict] = []

INTERVIEW_PREP_DATA = {
    "software engineer": {
        "tips": [
            "Practice coding on LeetCode/HackerRank, focusing on arrays, dynamic programming, and graphs.",
            "Review system design concepts: scalability, load balancing, databases, and caching.",
            "Prepare STAR format stories for behavioral questions about technical teamwork and conflict resolution."
        ],
        "questions": [
            "Explain the difference between a process and a thread.",
            "How would you design a URL shortening service like TinyURL?",
            "Tell me about a time you had to debug a complex production issue."
        ]
    },
    "product manager": {
        "tips": [
            "Practice product design frameworks: Circles method, user personas, and prioritization.",
            "Be prepared to answer metric-based questions (e.g., 'How would you measure success for Google Photos?').",
            "Be structured and keep user-centric design at the core of all answers."
        ],
        "questions": [
            "What is your favorite product and how would you improve it?",
            "How do you prioritize features when resources are limited?",
            "How would you handle a disagreement between engineering and design on a feature?"
        ]
    },
    "data analyst": {
        "tips": [
            "Brush up on advanced SQL: window functions, CTEs, joins, and optimizations.",
            "Prepare to talk about statistical concepts: hypothesis testing, A/B testing, and regression analysis.",
            "Practice explaining technical data findings to non-technical stakeholders."
        ],
        "questions": [
            "How do you handle missing or corrupt data in a dataset?",
            "Explain the difference between inner join, left join, and outer join.",
            "How would you design an A/B test for a new landing page feature?"
        ]
    }
}

@mcp.tool()
def save_study_plan(student_name: str, subject: str, exam_date: str, schedule: dict) -> str:
    """Saves a personalized study plan for a student.

    Args:
        student_name: The name of the student.
        subject: The subject or exam name (e.g., 'Chemistry').
        exam_date: Date of the exam (YYYY-MM-DD).
        schedule: Dictionary containing details of the study schedule.

    Returns:
        Confirmation message that the study plan was successfully saved.
    """
    key = f"{student_name.lower()}_{subject.lower()}"
    STUDY_PLANS[key] = {
        "student_name": student_name,
        "subject": subject,
        "exam_date": exam_date,
        "schedule": schedule
    }
    logger.info(f"Saved study plan for {student_name} - {subject} (Exam: {exam_date})")
    return f"Successfully saved study plan for {student_name} on subject '{subject}' (Exam Date: {exam_date})."

@mcp.tool()
def get_study_plans(student_name: str) -> str:
    """Retrieves all saved study plans for a student.

    Args:
        student_name: The name of the student.

    Returns:
        JSON string containing the student's study plans.
    """
    plans = [plan for key, plan in STUDY_PLANS.items() if plan["student_name"].lower() == student_name.lower()]
    return json.dumps(plans, indent=2)

@mcp.tool()
def add_job_application(company: str, role: str, deadline: str, notes: str = "") -> str:
    """Adds a new job application to the tracking list.

    Args:
        company: The name of the company (e.g., 'Google').
        role: The role/title applied for (e.g., 'Software Engineer').
        deadline: The application or interview deadline (YYYY-MM-DD).
        notes: Additional information, preparation details, or status updates.

    Returns:
        Confirmation message that the job application tracking entry was added.
    """
    entry = {
        "company": company,
        "role": role,
        "deadline": deadline,
        "notes": notes,
        "status": "Applied"
    }
    JOB_APPLICATIONS.append(entry)
    logger.info(f"Added job application: {role} at {company} (Deadline: {deadline})")
    return f"Successfully added job application: {role} at {company} (Deadline: {deadline})."

@mcp.tool()
def get_job_applications() -> str:
    """Retrieves all tracked job applications.

    Returns:
        JSON string containing all job applications.
    """
    return json.dumps(JOB_APPLICATIONS, indent=2)

@mcp.tool()
def get_interview_tips(role: str) -> str:
    """Retrieves specific interview preparation tips and sample questions for a role.

    Args:
        role: The job role (e.g. 'Software Engineer', 'Product Manager', 'Data Analyst').

    Returns:
        JSON string containing tips and sample questions.
    """
    norm_role = role.lower()
    for key, data in INTERVIEW_PREP_DATA.items():
        if key in norm_role:
            return json.dumps(data, indent=2)
            
    # Default fall back response
    fallback = {
        "tips": [
            "Research the company's core values, culture, and products thoroughly.",
            "Prepare STAR stories highlighting your project achievements and problem solving.",
            "Prepare thoughtful questions to ask the interviewer about team culture and growth."
        ],
        "questions": [
            "Tell me about a challenging project you worked on and how you handled obstacles.",
            "Why do you want to join our company?",
            "How do you handle tight deadlines or changing requirements?"
        ]
    }
    return json.dumps(fallback, indent=2)

if __name__ == "__main__":
    mcp.run(transport="stdio")
