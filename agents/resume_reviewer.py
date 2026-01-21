from typing import Any
import json
import os
from dotenv import load_dotenv
from pydantic import ValidationError

from models.schemas import ResumeFeedback, InterviewState
from utils.logger import setup_logger
from utils.parser import parse_json_response, clean_text
from utils.llm_provider import get_llm_provider
from langchain_core.messages import HumanMessage


load_dotenv()

logger = setup_logger(__name__)


def load_prompt(prompt_file: str) -> str:
    """Load prompt template from file"""
    try:
        with open(f"prompts/{prompt_file}", "r") as f:
            return f.read()
    except FileNotFoundError:
        logger.error(f"Prompt file not found: {prompt_file}")
        raise


def resume_reviewer_agent(state: dict) -> dict:
    """
    Agent 1: Resume Reviewer
    Evaluates clarity, impact, seniority alignment
    """
    logger.info("=== Resume Reviewer Agent Starting ===")
    
    resume_text = state["resume_text"]
    job_description = state["job_description"]
    
    # Load prompt template
    prompt_template = load_prompt("resume_reviewer.txt")
    # Use string replacement instead of format to avoid issues with JSON braces
    prompt = prompt_template.replace("{resume_text}", resume_text).replace("{job_description}", job_description)
    
    # Get LLM provider and generate response
    llm = get_llm_provider()
    response_text = llm.generate_content(prompt, temperature=0.3, max_tokens=4000)
    
    logger.debug(f"Resume Reviewer Response: {response_text[:200]}...")
    
    # Parse JSON response
    try:
        parsed = parse_json_response(response_text)
        resume_feedback = ResumeFeedback(**parsed)
        state["resume_feedback"] = resume_feedback.model_dump()
        logger.info("✓ Resume Feedback generated successfully")
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse resume reviewer response: {str(e)}")
        # Retry once with stricter prompt
        logger.info("Retrying Resume Reviewer Agent...")
        response = llm.invoke([HumanMessage(content=prompt)])
        parsed = parse_json_response(response.content)
        resume_feedback = ResumeFeedback(**parsed)
        state["resume_feedback"] = resume_feedback.model_dump()
    
    return state


__all__ = ["resume_reviewer_agent", "load_prompt"]
