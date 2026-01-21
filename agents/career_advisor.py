from typing import Any
import json
import os
from dotenv import load_dotenv
from pydantic import ValidationError

from models.schemas import CareerStrategy
from utils.logger import setup_logger
from utils.parser import parse_json_response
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


def career_path_advisor_agent(state: dict) -> dict:
    """
    Agent 5: Career Path Advisor Agent
    Synthesizes all prior agent outputs into actionable career strategy
    """
    logger.info("=== Career Path Advisor Agent Starting ===")
    
    resume_text = state.get("resume_text", "")
    job_description = state.get("job_description", "")
    resume_feedback = state.get("resume_feedback", {})
    ats_analysis = state.get("ats_analysis", {})
    interview_questions = state.get("interview_questions", {})
    answer_evaluations = state.get("answer_evaluations", [])
    
    # Load prompt template
    prompt_template = load_prompt("career_advisor.txt")
    prompt = (prompt_template
        .replace("{resume_text}", resume_text)
        .replace("{job_description}", job_description)
        .replace("{resume_feedback}", json.dumps(resume_feedback, indent=2))
        .replace("{ats_analysis}", json.dumps(ats_analysis, indent=2))
        .replace("{interview_questions}", json.dumps(interview_questions, indent=2))
        .replace("{answer_evaluations}", json.dumps(answer_evaluations, indent=2))
    )
    
    # Get LLM provider and generate response
    llm = get_llm_provider()
    response_text = llm.generate_content(prompt, temperature=0.4, max_tokens=3500)
    
    logger.debug(f"Career Advisor Response: {response_text[:200]}...")
    
    # Parse JSON response
    try:
        parsed = parse_json_response(response_text)
        career_strategy = CareerStrategy(**parsed)
        state["career_strategy"] = career_strategy.model_dump()
        logger.info(f"✓ Career Strategy Generated - Readiness: {career_strategy.readiness_score}/100")
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse career strategy response: {str(e)}")
        # Retry once
        logger.info("Retrying Career Path Advisor...")
        response = llm.invoke([HumanMessage(content=prompt)])
        parsed = parse_json_response(response.content)
        career_strategy = CareerStrategy(**parsed)
        state["career_strategy"] = career_strategy.model_dump()
    
    return state


__all__ = ["career_path_advisor_agent", "load_prompt"]
