from langgraph.graph import StateGraph, END
from typing import TypedDict, Dict, Any, Optional
import json
import os
from dotenv import load_dotenv

load_dotenv()

from agents import (
    resume_reviewer_agent,
    ats_optimization_agent,
    interview_question_generator,
    answer_evaluator_agent,
    career_path_advisor_agent,
)
from utils.logger import setup_logger

logger = setup_logger(__name__)


class InterviewState(TypedDict):
    """Shared state across all agents"""
    resume_text: str
    job_description: str
    resume_feedback: Optional[Dict[str, Any]]
    ats_analysis: Optional[Dict[str, Any]]
    interview_questions: Optional[Dict[str, Any]]
    interview_answers: Optional[Dict[int, str]]
    answer_evaluations: Optional[list]
    career_strategy: Optional[Dict[str, Any]]


def build_workflow():
    """Build LangGraph workflow with deterministic agent execution"""
    
    logger.info("Building LangGraph workflow...")
    
    workflow = StateGraph(InterviewState)
    
    # Add nodes (agents)
    workflow.add_node("resume_reviewer", resume_reviewer_agent)
    workflow.add_node("ats_optimizer", ats_optimization_agent)
    workflow.add_node("interview_generator", interview_question_generator)
    workflow.add_node("answer_evaluator", answer_evaluator_agent)
    workflow.add_node("career_advisor", career_path_advisor_agent)
    
    # Define edges (sequential flow)
    workflow.add_edge("resume_reviewer", "ats_optimizer")
    workflow.add_edge("ats_optimizer", "interview_generator")
    workflow.add_edge("interview_generator", "answer_evaluator")
    workflow.add_edge("answer_evaluator", "career_advisor")
    workflow.add_edge("career_advisor", END)
    
    # Set entry point
    workflow.set_entry_point("resume_reviewer")
    
    logger.info("Workflow built successfully")
    return workflow.compile()


def run_workflow(
    resume_text: str,
    job_description: str,
    interview_answers: Optional[Dict[int, str]] = None,
) -> Dict[str, Any]:
    """
    Execute the complete multi-agent workflow
    
    Args:
        resume_text: Extracted resume text
        job_description: Job description text
        interview_answers: Optional dict of {question_index: answer_text}
    
    Returns:
        Complete state with all agent outputs
    """
    logger.info("=" * 80)
    logger.info("STARTING MULTI-AGENT INTERVIEW COACHING WORKFLOW")
    logger.info("=" * 80)
    
    # Build workflow
    graph = build_workflow()
    
    # Initialize state
    initial_state: InterviewState = {
        "resume_text": resume_text,
        "job_description": job_description,
        "resume_feedback": None,
        "ats_analysis": None,
        "interview_questions": None,
        "interview_answers": interview_answers or {},
        "answer_evaluations": None,
        "career_strategy": None,
    }
    
    # Execute workflow
    try:
        final_state = graph.invoke(initial_state)
        
        logger.info("=" * 80)
        logger.info("WORKFLOW COMPLETED SUCCESSFULLY")
        logger.info("=" * 80)
        
        return final_state
    
    except Exception as e:
        logger.error(f"Workflow execution failed: {str(e)}", exc_info=True)
        raise


def get_workflow_summary(final_state: Dict[str, Any]) -> Dict[str, Any]:
    """Extract key metrics from final state"""
    summary = {
        "resume_clarity_score": final_state.get("resume_feedback", {}).get("clarity_score"),
        "resume_impact_score": final_state.get("resume_feedback", {}).get("impact_score"),
        "resume_hire_signal": final_state.get("resume_feedback", {}).get("hire_signal"),
        "ats_score": final_state.get("ats_analysis", {}).get("ats_score"),
        "interview_readiness": {
            "total_questions": len(final_state.get("interview_questions", {}).get("round_1_behavioral", []))
                              + len(final_state.get("interview_questions", {}).get("round_2_technical", []))
                              + len(final_state.get("interview_questions", {}).get("round_3_situational", [])),
            "answers_evaluated": len(final_state.get("answer_evaluations", []))
        },
        "career_readiness_score": final_state.get("career_strategy", {}).get("readiness_score"),
        "career_verdict": final_state.get("career_strategy", {}).get("career_verdict"),
        "timeline_to_ready": final_state.get("career_strategy", {}).get("timeline_to_ready"),
    }
    return summary
