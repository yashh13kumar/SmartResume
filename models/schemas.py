from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class ResumeFeedback(BaseModel):
    strengths: List[str] = Field(description="Key strengths identified in the resume")
    weaknesses: List[str] = Field(description="Areas for improvement")
    red_flags: List[str] = Field(description="Concerns or red flags")
    hire_signal: str = Field(
        description="Hire/No-Hire/Conditional assessment"
    )
    clarity_score: int = Field(ge=0, le=100, description="Clarity score 0-100")
    impact_score: int = Field(ge=0, le=100, description="Impact score 0-100")
    seniority_alignment: str = Field(description="Alignment with seniority level")


class ATSAnalysis(BaseModel):
    ats_score: int = Field(ge=0, le=100, description="ATS compatibility score")
    keyword_coverage: Dict[str, bool] = Field(
        description="Keywords found/missing per ATS"
    )
    missing_keywords: List[str] = Field(description="Critical missing keywords")
    formatting_risks: List[str] = Field(description="Formatting issues detected")
    recommendations: List[str] = Field(description="Structural improvement suggestions")


class InterviewQuestion(BaseModel):
    round_number: int = Field(description="Interview round (1-3)")
    question_type: str = Field(description="behavioral/technical/situational")
    question: str = Field(description="The interview question")
    focus_area: str = Field(description="Which resume weakness or skill gap")
    difficulty: str = Field(description="Easy/Medium/Hard")


class InterviewQuestions(BaseModel):
    round_1_behavioral: List[InterviewQuestion] = Field(
        description="Round 1: behavioral & background"
    )
    round_2_technical: List[InterviewQuestion] = Field(
        description="Round 2: technical deep-dive"
    )
    round_3_situational: List[InterviewQuestion] = Field(
        description="Round 3: role-specific scenarios"
    )


class AnswerEvaluation(BaseModel):
    question_index: int = Field(description="Index of the question answered")
    question: str = Field(description="The question that was answered")
    answer: str = Field(description="The candidate's answer")
    depth_score: int = Field(ge=0, le=100, description="Answer depth 0-100")
    clarity_score: int = Field(ge=0, le=100, description="Answer clarity 0-100")
    relevance_score: int = Field(ge=0, le=100, description="Answer relevance 0-100")
    strengths: List[str] = Field(description="What was done well")
    weaknesses: List[str] = Field(description="Areas to improve")
    follow_up_needed: bool = Field(description="Does this need follow-up probing")
    hire_signal: str = Field(description="Hire/No-Hire/Conditional for this answer")


class CareerStrategy(BaseModel):
    career_verdict: str = Field(description="Overall readiness assessment")
    readiness_score: int = Field(ge=0, le=100, description="Overall readiness 0-100")
    current_level: str = Field(description="Assessed current career level")
    next_roles: List[str] = Field(description="Realistic next 2-3 roles")
    skill_gaps: List[str] = Field(description="Critical skill gaps to address")
    strengths_to_leverage: List[str] = Field(description="Key strengths to build on")
    day_30_milestones: List[str] = Field(description="30-day action items")
    day_90_milestones: List[str] = Field(description="90-day action items")
    day_180_milestones: List[str] = Field(description="180-day action items")
    timeline_to_ready: str = Field(description="Estimated time until role-ready")


class InterviewState(BaseModel):
    """Shared state across all agents"""

    resume_text: str
    job_description: str
    resume_feedback: Optional[ResumeFeedback] = None
    ats_analysis: Optional[ATSAnalysis] = None
    interview_questions: Optional[InterviewQuestions] = None
    interview_answers: Optional[Dict[int, str]] = None
    answer_evaluations: Optional[List[AnswerEvaluation]] = None
    career_strategy: Optional[CareerStrategy] = None


# Input models for Streamlit
class ResumeUpload(BaseModel):
    resume_text: str
    job_description: str


class InterviewAnswerSubmission(BaseModel):
    answers: Dict[int, str]  # question_index -> answer_text
