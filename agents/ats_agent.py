from typing import Any
import json
import os
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage

from models.schemas import ATSAnalysis
from utils.logger import setup_logger
from utils.parser import parse_json_response
from utils.llm_provider import get_llm_provider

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


def ats_optimization_agent(state: dict) -> dict:
    """
    Agent 2: ATS Optimization Agent
    Simulates ATS parsing, checks keyword coverage, detects formatting risks
    """
    logger.info("=== ATS Optimization Agent Starting ===")
    
    resume_text = state["resume_text"]
    job_description = state["job_description"]
    
    # Load prompt template
    prompt_template = load_prompt("ats_agent.txt")
    prompt = prompt_template.replace("{resume_text}", resume_text).replace("{job_description}", job_description)
    
    # Get LLM provider and generate response
    llm = get_llm_provider()
    response_text = llm.generate_content(prompt, temperature=0.3, max_tokens=4000)
    
    logger.debug(f"ATS Agent Response: {response_text[:200]}...")
    
    # Parse JSON response
    try:
        parsed = parse_json_response(response_text)
        ats_analysis = ATSAnalysis(**parsed)
        state["ats_analysis"] = ats_analysis.model_dump()
        logger.info(f"✓ ATS Analysis generated - Score: {ats_analysis.ats_score}/100")
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse ATS response: {str(e)}")
        # Retry once
        logger.info("Retrying ATS Agent...")
        response = llm.invoke([HumanMessage(content=prompt)])
        parsed = parse_json_response(response.content)
        ats_analysis = ATSAnalysis(**parsed)
        state["ats_analysis"] = ats_analysis.model_dump()
    
    return state


__all__ = ["ats_optimization_agent", "load_prompt"]
