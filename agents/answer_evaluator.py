from typing import Any
import json
import os
from dotenv import load_dotenv

from models.schemas import AnswerEvaluation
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


def answer_evaluator_agent(state: dict) -> dict:
    """
    Agent 4: Answer Evaluator Agent
    Scores candidate answers, detects shallow reasoning, identifies follow-up needs
    """
    logger.info("=== Answer Evaluator Agent Starting ===")
    
    interview_questions = state.get("interview_questions", {})
    interview_answers = state.get("interview_answers", {})
    resume_text = state.get("resume_text", "")
    job_description = state.get("job_description", "")
    
    if not interview_answers:
        logger.warning("No interview answers provided, skipping evaluation")
        state["answer_evaluations"] = []
        return state
    
    # Flatten all questions from all rounds
    all_questions = []
    
    round_1 = interview_questions.get("round_1_behavioral", [])
    round_2 = interview_questions.get("round_2_technical", [])
    round_3 = interview_questions.get("round_3_situational", [])
    
    all_questions.extend([(i, q) for i, q in enumerate(round_1)])
    all_questions.extend([(i + len(round_1), q) for i, q in enumerate(round_2)])
    all_questions.extend([(i + len(round_1) + len(round_2), q) for i, q in enumerate(round_3)])
    
    # Load prompt template
    prompt_template = load_prompt("evaluator.txt")
    
    evaluations = []
    llm = get_llm_provider()
    
    # Evaluate each answer
    for question_index, answer_text in interview_answers.items():
        question_index = int(question_index)
        
        if question_index >= len(all_questions):
            logger.warning(f"Question index {question_index} out of range")
            continue
        
        _, question_obj = all_questions[question_index]
        question_text = question_obj.get("question", "")
        
        prompt = prompt_template.replace("{question}", question_text).replace("{answer}", answer_text).replace("{job_description}", job_description).replace("{resume_text}", resume_text)
        
        try:
            response_text = llm.generate_content(prompt, temperature=0.4, max_tokens=3000)
            
            parsed = parse_json_response(response_text)
            parsed["question_index"] = question_index
            parsed["question"] = question_text
            parsed["answer"] = answer_text
            
            evaluation = AnswerEvaluation(**parsed)
            evaluations.append(evaluation.model_dump())
            logger.info(f"✓ Evaluated answer {question_index + 1}")
        except json.JSONDecodeError as e:
            logger.error(f"Failed to evaluate answer {question_index}: {str(e)}")
            continue
    
    state["answer_evaluations"] = evaluations
    logger.info(f"✓ Evaluated {len(evaluations)} answers")
    
    return state


__all__ = ["answer_evaluator_agent", "load_prompt"]
