from typing import Any
import json
import os
from dotenv import load_dotenv
from pydantic import ValidationError

from models.schemas import InterviewQuestions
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


def interview_question_generator(state: dict) -> dict:
    """
    Agent 3: Interview Question Generator
    Generates role-specific interview questions, focused on resume weaknesses
    """
    logger.info("=== Interview Question Generator Starting ===")
    
    resume_text = state["resume_text"]
    job_description = state["job_description"]
    resume_feedback = state.get("resume_feedback", {})
    ats_analysis = state.get("ats_analysis", {})
    
    resume_weaknesses = resume_feedback.get("weaknesses", [])
    missing_keywords = ats_analysis.get("missing_keywords", [])
    
    # Load prompt template
    prompt_template = load_prompt("interview_agent.txt")
    prompt = prompt_template.replace("{resume_text}", resume_text).replace("{job_description}", job_description).replace("{resume_weaknesses}", str(resume_weaknesses)).replace("{missing_keywords}", str(missing_keywords))
    
    # Get LLM provider and generate response
    llm = get_llm_provider()
    response_text = llm.generate_content(prompt, temperature=0.5, max_tokens=4000)
    
    logger.debug(f"Interview Agent Response: {response_text[:200]}...")
    
    # Parse JSON response
    try:
        parsed = parse_json_response(response_text)
        interview_questions = InterviewQuestions(**parsed)
        state["interview_questions"] = interview_questions.model_dump()
        
        total_questions = (
            len(interview_questions.round_1_behavioral) +
            len(interview_questions.round_2_technical) +
            len(interview_questions.round_3_situational)
        )
        logger.info(f"✓ Generated {total_questions} interview questions")
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse interview questions response: {str(e)}")
        # Retry once
        logger.info("Retrying Interview Question Generator...")
        response = llm.invoke([HumanMessage(content=prompt)])
        parsed = parse_json_response(response.content)
        interview_questions = InterviewQuestions(**parsed)
        state["interview_questions"] = interview_questions.model_dump()
    
    return state


__all__ = ["interview_question_generator", "load_prompt"]
