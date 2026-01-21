import streamlit as st
import json
from pathlib import Path
import tempfile
from typing import Optional, Dict, Any
import os
from dotenv import load_dotenv

load_dotenv()

from graph.workflow import run_workflow, get_workflow_summary
from utils.parser import extract_resume_text, clean_text
from utils.logger import setup_logger

logger = setup_logger(__name__)

# Page config
st.set_page_config(
    page_title="SmartResume - Master Your Tech Interview",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS
st.markdown("""
<style>
    /* Hero Section */
    .hero-title {
        font-size: 56px;
        font-weight: 900;
        text-align: center;
        margin: 40px 0 20px 0;
        line-height: 1.2;
        color: #1a202c;
    }
    
    .hero-subtitle {
        font-size: 20px;
        text-align: center;
        margin: 20px 0 60px 0;
        color: #4a5568;
        line-height: 1.6;
    }
    
    /* Feature Cards */
    .feature-card {
        background: linear-gradient(135deg, #f5f7fa 0%, #ffffff 100%);
        border-radius: 16px;
        padding: 40px;
        text-align: center;
        border: 1px solid #e2e8f0;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.07);
        transition: transform 0.3s ease, box-shadow 0.3s ease;
    }
    
    .feature-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 12px 24px rgba(0, 0, 0, 0.15);
    }
    
    .feature-icon {
        font-size: 48px;
        margin-bottom: 20px;
    }
    
    .feature-title {
        font-size: 24px;
        font-weight: 700;
        margin: 15px 0;
        color: #1a202c;
    }
    
    .feature-description {
        font-size: 16px;
        color: #5a6c7d;
        line-height: 1.6;
    }
    
    /* Buttons */
    .primary-button {
        background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
        color: white;
        padding: 12px 32px;
        border-radius: 8px;
        font-weight: 600;
        text-decoration: none;
        display: inline-block;
        margin-top: 30px;
        transition: transform 0.2s ease;
    }
    
    .primary-button:hover {
        transform: scale(1.05);
    }
    
    /* Metric Card */
    .metric-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        margin: 10px 0;
    }
    
    .success {
        color: #09ab3b;
        font-weight: bold;
    }
    
    .warning {
        color: #ff6c31;
        font-weight: bold;
    }
    
    .danger {
        color: #d74e09;
        font-weight: bold;
    }
    
    .header {
        font-size: 32px;
        font-weight: 700;
        margin: 40px 0 20px 0;
        color: #1a202c;
    }
    
    .subheader {
        font-size: 18px;
        font-weight: bold;
        margin: 15px 0 8px 0;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if "workflow_executed" not in st.session_state:
    st.session_state.workflow_executed = False
    st.session_state.final_state = None
    st.session_state.resume_text = None
    st.session_state.job_description = None
    st.session_state.show_landing = True
    st.session_state.current_page = "landing"
    st.session_state.saved_analyses = []


def render_top_nav():
    """Render the top navigation bar"""
    st.markdown("""
    <style>
        .top-nav {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 16px 32px;
            background: white;
            border-bottom: 1px solid #e2e8f0;
            margin: -40px -40px 30px -40px;
            padding-top: 20px;
            padding-bottom: 20px;
        }
        
        .logo-section {
            display: flex;
            align-items: center;
            gap: 12px;
        }
        
        .logo-icon {
            background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
            border-radius: 10px;
            width: 40px;
            height: 40px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-weight: 900;
            font-size: 24px;
        }
        
        .logo-text {
            font-size: 20px;
            font-weight: 700;
            color: #1a202c;
        }
        
        .logo-text span {
            color: #4f46e5;
        }
        
        .nav-links {
            display: flex;
            gap: 32px;
            align-items: center;
        }
        
        .nav-button {
            text-decoration: none;
            color: #5a6c7d;
            font-weight: 500;
            font-size: 14px;
            padding: 8px 16px;
            border-radius: 6px;
            transition: all 0.2s ease;
            cursor: pointer;
            border: none;
            background: transparent;
        }
        
        .nav-button:hover {
            color: #4f46e5;
            background: #f0f2f6;
        }
        
        .nav-button.active {
            color: #4f46e5;
            font-weight: 600;
        }
    </style>
    
    <div class="top-nav">
        <div class="logo-section">
            <div class="logo-icon">S</div>
            <div class="logo-text">Smart<span>Resume</span></div>
        </div>
        <div class="nav-links">
            <button class="nav-button" onclick="window.location.hash='dashboard'" style="color: #4f46e5; font-weight: 600;">📊 Dashboard</button>
            <button class="nav-button" onclick="window.location.hash='saved'">📁 Saved Analyses</button>
            <button class="nav-button" onclick="window.location.hash='profile'">👤 Profile</button>
        </div>
    </div>
    """, unsafe_allow_html=True)


def render_header():
    """Render application header with settings"""
    col1, col2 = st.columns([4, 1])
    
    with col1:
        st.markdown("")  # Empty space for alignment
    
    with col2:
        with st.expander("⚙️ Settings"):
            current_provider = os.getenv("LLM_PROVIDER", "groq")
            provider = st.selectbox(
                "LLM Provider",
                ["google", "groq"],
                index=0 if current_provider == "google" else 1,
                help="Google Gemini (with Groq fallback) or Groq (direct)"
            )
            
            # Store provider in session state
            if "llm_provider" not in st.session_state:
                st.session_state.llm_provider = current_provider
            
            if provider != st.session_state.llm_provider:
                st.session_state.llm_provider = provider
                st.warning(f"⚠️ Switched to {provider.upper()}. Provider will be used for next analysis.")
            
            # Show status for each provider
            if provider == "google":
                if os.getenv("GEMINI_API_KEY"):
                    st.success("✅ Google Gemini configured")
                    if os.getenv("GROQ_API_KEY"):
                        st.info("💡 Groq available as fallback")
                    else:
                        st.warning("⚠️ No Groq fallback. Get free key: https://console.groq.com/keys")
                else:
                    st.error("❌ GEMINI_API_KEY missing")
            else:  # groq
                if os.getenv("GROQ_API_KEY"):
                    st.success("✅ Groq configured - READY TO USE")
                else:
                    st.error("❌ GROQ_API_KEY missing. Get free key: https://console.groq.com/keys")


def render_dashboard_page():
    """Render the dashboard page"""
    render_top_nav()
    
    st.markdown("# 📊 Dashboard")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Analyses", len(st.session_state.saved_analyses))
    
    with col2:
        st.metric("Current Analysis", "Ready" if st.session_state.workflow_executed else "Pending")
    
    with col3:
        st.metric("Profile Status", "Complete")
    
    with col4:
        st.metric("Interviews Completed", "0")
    
    st.markdown("---")
    
    if st.button("🚀 Start New Analysis", use_container_width=True):
        st.session_state.show_landing = False
        st.session_state.current_page = "analysis"
        st.rerun()
    
    st.markdown("### Recent Analyses")
    if st.session_state.saved_analyses:
        for analysis in st.session_state.saved_analyses:
            st.write(f"📄 {analysis.get('job_title', 'Analysis')} - {analysis.get('date', 'N/A')}")
    else:
        st.info("No analyses yet. Start a new analysis to get started!")


def render_saved_analyses_page():
    """Render saved analyses page"""
    render_top_nav()
    
    st.markdown("# 📁 Saved Analyses")
    
    if not st.session_state.saved_analyses:
        st.info("No saved analyses yet. Create one to get started!")
        if st.button("Create Analysis"):
            st.session_state.show_landing = False
            st.session_state.current_page = "analysis"
            st.rerun()
    else:
        for i, analysis in enumerate(st.session_state.saved_analyses):
            with st.expander(f"📄 {analysis.get('job_title', 'Analysis')} - {analysis.get('date', 'N/A')}"):
                st.write(f"**Job Title:** {analysis.get('job_title', 'N/A')}")
                st.write(f"**Company:** {analysis.get('company', 'N/A')}")
                st.write(f"**Date:** {analysis.get('date', 'N/A')}")
                st.write(f"**Resume Score:** {analysis.get('resume_score', 0)}/100")
                st.write(f"**ATS Score:** {analysis.get('ats_score', 0)}/100")
                
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("View Details", key=f"view_{i}"):
                        st.session_state.current_analysis = analysis
                        st.rerun()
                with col2:
                    if st.button("Delete", key=f"delete_{i}"):
                        st.session_state.saved_analyses.pop(i)
                        st.rerun()


def render_profile_page():
    """Render user profile page"""
    render_top_nav()
    
    st.markdown("# 👤 Profile")
    
    with st.form("profile_form"):
        st.markdown("### Personal Information")
        
        col1, col2 = st.columns(2)
        with col1:
            full_name = st.text_input("Full Name", value=st.session_state.get("user_name", ""))
        with col2:
            email = st.text_input("Email", value=st.session_state.get("user_email", ""))
        
        st.markdown("### Career Info")
        
        col1, col2 = st.columns(2)
        with col1:
            current_role = st.text_input("Current Role", value=st.session_state.get("current_role", ""))
        with col2:
            experience = st.number_input("Years of Experience", min_value=0, max_value=50, value=st.session_state.get("experience", 0))
        
        st.markdown("### Preferences")
        
        col1, col2 = st.columns(2)
        with col1:
            target_role = st.text_input("Target Role", value=st.session_state.get("target_role", ""))
        with col2:
            preferred_industry = st.text_input("Preferred Industry", value=st.session_state.get("industry", ""))
        
        if st.form_submit_button("💾 Save Profile", use_container_width=True):
            st.session_state.user_name = full_name
            st.session_state.user_email = email
            st.session_state.current_role = current_role
            st.session_state.experience = experience
            st.session_state.target_role = target_role
            st.session_state.industry = preferred_industry
            st.success("✅ Profile saved successfully!")


def render_analysis_page():
    """Render the main analysis page"""
    render_top_nav()


def render_landing_page():
    """Render the landing page with hero and feature cards"""
    # Logo and branding - centered
    st.markdown("""
    <div style="display: flex; align-items: center; justify-content: center; margin: 60px 0 40px 0;">
        <div style="background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%); 
                    border-radius: 14px; width: 80px; height: 80px; 
                    display: flex; align-items: center; justify-content: center;
                    margin-right: 20px; box-shadow: 0 8px 16px rgba(79, 70, 229, 0.3);">
            <span style="font-size: 48px; color: white; font-weight: 900;">S</span>
        </div>
        <h2 style="margin: 0; font-size: 48px; font-weight: 700; color: #1a202c;">
            Smart<span style="color: #4f46e5;">Resume</span>
        </h2>
    </div>
    """, unsafe_allow_html=True)
    
    # AI-Powered Badge
    st.markdown("""
    <div style="text-align: center; margin-bottom: 40px;">
        <span style="background: #e0e7ff; color: #4f46e5; padding: 8px 16px; border-radius: 20px; 
                     font-size: 13px; font-weight: 600; letter-spacing: 0.5px;">
            🤖 AI-POWERED CAREER COACH
        </span>
    </div>
    """, unsafe_allow_html=True)
    
    # Hero Section
    st.markdown('<h1 class="hero-title">Master Your Next<br><span style="color: #4f46e5;">Tech Interview</span></h1>', unsafe_allow_html=True)
    
    st.markdown(
        '<p class="hero-subtitle">Optimize your resume for ATS, get personalized career strategies, and '
        'practice with an AI interviewer tailored to your target job.</p>',
        unsafe_allow_html=True
    )
    
    # Feature Cards
    st.markdown("")  # Spacing
    
    col1, col2, col3 = st.columns(3, gap="large")
    
    with col1:
        st.markdown("""
        <div class="feature-card">
            <div class="feature-icon">📄</div>
            <div class="feature-title">Resume Check</div>
            <div class="feature-description">Instant feedback on formatting, keywords, and ATS compatibility.</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="feature-card">
            <div class="feature-icon">💼</div>
            <div class="feature-title">Job Matching</div>
            <div class="feature-description">Analyze how well your profile fits specific job descriptions.</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div class="feature-card">
            <div class="feature-icon">💬</div>
            <div class="feature-title">AI Interviews</div>
            <div class="feature-description">Practice technical and behavioral questions with real-time feedback.</div>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("")  # Spacing
    
    # Start button
    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        if st.button("🚀 Get Started", use_container_width=True, key="start_button"):
            st.session_state.show_landing = False
            st.session_state.current_page = "analysis"
            st.rerun()


def render_upload_section():
    """Render resume and job description upload section"""
    st.markdown('<div class="header">Step 1: Upload Resume & Job Description</div>', unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    resume_text = None
    with col1:
        st.markdown("**Upload Resume (PDF or DOCX)**")
        resume_file = st.file_uploader("Resume File", type=["pdf", "docx", "doc"], key="resume_upload")
        
        if resume_file:
            try:
                with tempfile.NamedTemporaryFile(delete=False, suffix=Path(resume_file.name).suffix) as tmp:
                    tmp.write(resume_file.getbuffer())
                    resume_text = extract_resume_text(tmp.name)
                    st.success(f"✓ Resume loaded ({len(resume_text)} characters)")
            except Exception as e:
                st.error(f"Error reading resume: {str(e)}")
    
    job_description = None
    with col2:
        st.markdown("**Paste Job Description**")
        job_description = st.text_area(
            "Job Description",
            height=200,
            placeholder="Paste the full job description here...",
            label_visibility="collapsed",
        )
    
    return resume_text, job_description


def render_interview_section():
    """Render interview questions and answers section"""
    st.markdown('<div class="header">Step 2: Answer Interview Questions</div>', unsafe_allow_html=True)
    
    if not st.session_state.final_state or not st.session_state.final_state.get("interview_questions"):
        st.info("Run the initial analysis first to generate interview questions.")
        return None
    
    interview_questions = st.session_state.final_state.get("interview_questions", {})
    
    answers = {}
    question_count = 0
    
    # Round 1: Behavioral
    if interview_questions.get("round_1_behavioral"):
        st.markdown("### Round 1: Behavioral & Background")
        for i, q in enumerate(interview_questions.get("round_1_behavioral", [])):
            question_count += 1
            st.markdown(f"**Q{question_count}: {q.get('question')}**")
            st.caption(f"Type: {q.get('question_type')} | Focus: {q.get('focus_area')} | Difficulty: {q.get('difficulty')}")
            
            answer = st.text_area(
                f"Your answer to Q{question_count}",
                height=100,
                key=f"answer_{question_count - 1}",
                label_visibility="collapsed",
                placeholder="Write your answer here...",
            )
            if answer.strip():
                answers[question_count - 1] = answer
            st.divider()
    
    # Round 2: Technical
    if interview_questions.get("round_2_technical"):
        st.markdown("### Round 2: Technical Deep-Dive")
        for i, q in enumerate(interview_questions.get("round_2_technical", [])):
            question_count += 1
            st.markdown(f"**Q{question_count}: {q.get('question')}**")
            st.caption(f"Type: {q.get('question_type')} | Focus: {q.get('focus_area')} | Difficulty: {q.get('difficulty')}")
            
            answer = st.text_area(
                f"Your answer to Q{question_count}",
                height=100,
                key=f"answer_{question_count - 1}",
                label_visibility="collapsed",
                placeholder="Write your answer here...",
            )
            if answer.strip():
                answers[question_count - 1] = answer
            st.divider()
    
    # Round 3: Situational
    if interview_questions.get("round_3_situational"):
        st.markdown("### Round 3: Situational & Role-Specific")
        for i, q in enumerate(interview_questions.get("round_3_situational", [])):
            question_count += 1
            st.markdown(f"**Q{question_count}: {q.get('question')}**")
            st.caption(f"Type: {q.get('question_type')} | Focus: {q.get('focus_area')} | Difficulty: {q.get('difficulty')}")
            
            answer = st.text_area(
                f"Your answer to Q{question_count}",
                height=100,
                key=f"answer_{question_count - 1}",
                label_visibility="collapsed",
                placeholder="Write your answer here...",
            )
            if answer.strip():
                answers[question_count - 1] = answer
            st.divider()
    
    return answers if answers else None


def render_results_section():
    """Render results from all agents"""
    if not st.session_state.workflow_executed or not st.session_state.final_state:
        return
    
    final_state = st.session_state.final_state
    
    # Summary metrics
    st.markdown('<div class="header">📊 Overall Assessment Summary</div>', unsafe_allow_html=True)
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        resume_signal = final_state.get("resume_feedback", {}).get("hire_signal", "N/A")
        color = "success" if "Strong" in resume_signal else "warning" if "Conditional" in resume_signal else "danger"
        st.metric(
            "Resume Hire Signal",
            resume_signal,
            delta=f"Clarity: {final_state.get('resume_feedback', {}).get('clarity_score', 0)}/100"
        )
    
    with col2:
        ats_score = final_state.get("ats_analysis", {}).get("ats_score", 0)
        st.metric("ATS Score", f"{ats_score}/100")
    
    with col3:
        readiness = final_state.get("career_strategy", {}).get("readiness_score", 0)
        st.metric("Career Readiness", f"{readiness}/100")
    
    with col4:
        timeline = final_state.get("career_strategy", {}).get("timeline_to_ready", "N/A")
        st.metric("Timeline", timeline)
    
    # Tabs for detailed results
    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        ["Resume Analysis", "ATS Report", "Interview Performance", "Answer Feedback", "Career Strategy"]
    )
    
    with tab1:
        render_resume_analysis(final_state)
    
    with tab2:
        render_ats_report(final_state)
    
    with tab3:
        render_interview_performance(final_state)
    
    with tab4:
        render_answer_feedback(final_state)
    
    with tab5:
        render_career_strategy(final_state)


def render_resume_analysis(final_state):
    """Render resume analysis results"""
    feedback = final_state.get("resume_feedback", {})
    
    st.markdown("### Resume Feedback")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### Strengths")
        for strength in feedback.get("strengths", []):
            st.success(f"✓ {strength}")
        
        st.markdown("#### Impact & Clarity")
        st.metric("Impact Score", f"{feedback.get('impact_score', 0)}/100")
        st.metric("Clarity Score", f"{feedback.get('clarity_score', 0)}/100")
    
    with col2:
        st.markdown("#### Weaknesses")
        for weakness in feedback.get("weaknesses", []):
            st.warning(f"⚠ {weakness}")
        
        st.markdown("#### Red Flags")
        for flag in feedback.get("red_flags", []):
            st.error(f"🚩 {flag}")
    
    st.markdown(f"**Seniority Alignment:** {feedback.get('seniority_alignment', 'N/A')}")


def render_ats_report(final_state):
    """Render ATS optimization report"""
    ats = final_state.get("ats_analysis", {})
    
    st.markdown("### ATS Compatibility Report")
    
    st.metric("ATS Score", f"{ats.get('ats_score', 0)}/100")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### Missing Keywords")
        if ats.get("missing_keywords"):
            for keyword in ats.get("missing_keywords", []):
                st.warning(f"• {keyword}")
        else:
            st.success("No critical keywords missing!")
        
        st.markdown("#### Keyword Coverage")
        keywords = ats.get("keyword_coverage", {})
        for keyword, found in keywords.items():
            if found:
                st.success(f"✓ {keyword}")
            else:
                st.warning(f"✗ {keyword}")
    
    with col2:
        st.markdown("#### Formatting Risks")
        if ats.get("formatting_risks"):
            for risk in ats.get("formatting_risks", []):
                st.warning(f"⚠ {risk}")
        else:
            st.success("No formatting risks detected!")
        
        st.markdown("#### Recommendations")
        for rec in ats.get("recommendations", []):
            st.info(f"💡 {rec}")


def render_interview_performance(final_state):
    """Render interview performance metrics"""
    questions = final_state.get("interview_questions", {})
    evaluations = final_state.get("answer_evaluations", [])
    
    st.markdown("### Interview Performance")
    
    total_questions = (
        len(questions.get("round_1_behavioral", [])) +
        len(questions.get("round_2_technical", [])) +
        len(questions.get("round_3_situational", []))
    )
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Questions", total_questions)
    with col2:
        st.metric("Answers Evaluated", len(evaluations))
    with col3:
        if evaluations:
            avg_depth = sum(e.get("depth_score", 0) for e in evaluations) / len(evaluations)
            st.metric("Average Depth Score", f"{avg_depth:.0f}/100")
    
    if evaluations:
        st.markdown("#### Question-by-Question Breakdown")
        for eval_data in evaluations:
            with st.expander(f"Q{eval_data.get('question_index', 0) + 1}: {eval_data.get('question', 'N/A')[:60]}..."):
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Depth", f"{eval_data.get('depth_score', 0)}/100")
                with col2:
                    st.metric("Clarity", f"{eval_data.get('clarity_score', 0)}/100")
                with col3:
                    st.metric("Relevance", f"{eval_data.get('relevance_score', 0)}/100")
                
                st.markdown("**Strengths:**")
                for strength in eval_data.get("strengths", []):
                    st.success(f"✓ {strength}")
                
                st.markdown("**Areas to Improve:**")
                for weakness in eval_data.get("weaknesses", []):
                    st.warning(f"⚠ {weakness}")
                
                if eval_data.get("follow_up_needed"):
                    st.info("📌 This answer needs follow-up probing")


def render_answer_feedback(final_state):
    """Render detailed answer feedback"""
    evaluations = final_state.get("answer_evaluations", [])
    
    st.markdown("### Detailed Answer Evaluation")
    
    if not evaluations:
        st.info("Complete interview questions and answers to see feedback")
        return
    
    for eval_data in evaluations:
        with st.expander(f"Q{eval_data.get('question_index', 0) + 1}: Detailed Feedback"):
            st.markdown(f"**Question:** {eval_data.get('question', 'N/A')}")
            st.markdown(f"**Your Answer:** {eval_data.get('answer', 'N/A')}")
            
            st.markdown("**Scores:**")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Depth", eval_data.get("depth_score", 0))
            with col2:
                st.metric("Clarity", eval_data.get("clarity_score", 0))
            with col3:
                st.metric("Relevance", eval_data.get("relevance_score", 0))
            
            st.markdown(f"**Hire Signal:** {eval_data.get('hire_signal', 'N/A')}")


def render_career_strategy(final_state):
    """Render career strategy and roadmap"""
    strategy = final_state.get("career_strategy", {})
    
    st.markdown("### Career Strategy & Growth Plan")
    
    st.markdown(f"**Verdict:** {strategy.get('career_verdict', 'N/A')}")
    st.markdown(f"**Current Level:** {strategy.get('current_level', 'N/A')}")
    st.markdown(f"**Timeline to Ready:** {strategy.get('timeline_to_ready', 'N/A')}")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### Next Realistic Roles")
        for role in strategy.get("next_roles", []):
            st.info(f"→ {role}")
        
        st.markdown("#### Strengths to Leverage")
        for strength in strategy.get("strengths_to_leverage", []):
            st.success(f"✓ {strength}")
    
    with col2:
        st.markdown("#### Critical Skill Gaps")
        for gap in strategy.get("skill_gaps", []):
            st.warning(f"⚠ {gap}")
    
    st.markdown("#### 30-Day Milestones")
    for milestone in strategy.get("day_30_milestones", []):
        st.write(f"• {milestone}")
    
    st.markdown("#### 90-Day Milestones")
    for milestone in strategy.get("day_90_milestones", []):
        st.write(f"• {milestone}")
    
    st.markdown("#### 180-Day Milestones")
    for milestone in strategy.get("day_180_milestones", []):
        st.write(f"• {milestone}")


def main():
    """Main application flow with page routing"""
    # Route to different pages based on current_page
    current_page = st.session_state.get("current_page", "landing")
    
    if current_page == "landing" and st.session_state.get("show_landing", True):
        render_landing_page()
    
    elif current_page == "dashboard":
        render_dashboard_page()
    
    elif current_page == "saved":
        render_saved_analyses_page()
    
    elif current_page == "profile":
        render_profile_page()
    
    elif current_page == "analysis" or not st.session_state.get("show_landing", True):
        render_top_nav()
        render_header()
        
        st.divider()
        
        # Step 1: Upload
        resume_text, job_description = render_upload_section()
        
        st.divider()
        
        # Step 2: Run initial analysis
        col1, col2, col3 = st.columns([1, 1, 2])
        
        with col1:
            run_initial = st.button(
                "🚀 Run Initial Analysis",
                use_container_width=True,
                type="primary",
                disabled=not (resume_text and job_description)
            )
        
        with col2:
            if st.session_state.workflow_executed:
                st.success("✓ Analysis Complete")
        
        if run_initial and resume_text and job_description:
            with st.spinner("Running multi-agent analysis..."):
                try:
                    final_state = run_workflow(
                        resume_text=resume_text,
                        job_description=job_description,
                    )
                    st.session_state.final_state = final_state
                    st.session_state.workflow_executed = True
                    st.session_state.resume_text = resume_text
                    st.session_state.job_description = job_description
                    st.rerun()
                except Exception as e:
                    st.error(f"Error running analysis: {str(e)}")
                    logger.error(f"Workflow error: {str(e)}", exc_info=True)
        
        st.divider()
        
        # Step 3: Interview questions
        if st.session_state.workflow_executed:
            interview_answers = render_interview_section()
            
            st.divider()
            
            # Step 4: Complete workflow with answers
            col1, col2 = st.columns([1, 3])
            
            with col1:
                run_complete = st.button(
                    "📋 Evaluate Answers",
                    use_container_width=True,
                    type="primary",
                    disabled=not interview_answers or not st.session_state.final_state
                )
            
            if run_complete and interview_answers and st.session_state.final_state:
                with st.spinner("Evaluating answers and generating career strategy..."):
                    try:
                        final_state = run_workflow(
                            resume_text=st.session_state.resume_text,
                            job_description=st.session_state.job_description,
                            interview_answers=interview_answers,
                        )
                        st.session_state.final_state = final_state
                        st.session_state.workflow_executed = True
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error evaluating answers: {str(e)}")
                        logger.error(f"Evaluation error: {str(e)}", exc_info=True)
            
            st.divider()
            
            # Step 5: Results
            render_results_section()


if __name__ == "__main__":
    main()
