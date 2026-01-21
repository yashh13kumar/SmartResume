# SmartResume Workflow Documentation
## Complete Agent Architecture & LLM Integration Guide

---

## TABLE OF CONTENTS
1. [System Overview](#system-overview)
2. [Agent Architecture](#agent-architecture)
3. [LLM Integration](#llm-integration)
4. [Complete Workflow with Inputs/Outputs](#complete-workflow-with-inputsoutputs)
5. [Agent-by-Agent Details](#agent-by-agent-details)
6. [Data Flow Diagrams](#data-flow-diagrams)
7. [API Calls & Prompting](#api-calls--prompting)

---

## SYSTEM OVERVIEW

### Architecture Diagram
```
┌──────────────────────────────────────────────────────────────┐
│                     STREAMLIT FRONTEND (app.py)              │
│                  User Uploads Resume & Job JD                │
└──────────────────────────┬───────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────┐
│           LLM PROVIDER WRAPPER (utils/llm_provider.py)       │
│  ┌────────────────────────────────────────────────────────┐  │
│  │ PRIMARY: Groq (llama-3.3-70b-versatile)                │  │
│  │ FALLBACK: Google Gemini (gemini-2.5-flash)             │  │
│  │                                                        │  │
│  │ Features:                                             │  │
│  │ • Auto-fallback if primary fails                      │  │
│  │ • Configurable temperature & max_tokens               │  │
│  │ • Error handling & retry logic                        │  │
│  └────────────────────────────────────────────────────────┘  │
└──────────────────────────┬───────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────┐
│        LANGGRAPH WORKFLOW (graph/workflow.py)                │
│                 StateGraph Orchestration                      │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ STATE: InterviewState (TypedDict)                    │   │
│  │ • resume_text                                        │   │
│  │ • job_description                                    │   │
│  │ • resume_feedback (Agent 1 output)                   │   │
│  │ • ats_analysis (Agent 2 output)                      │   │
│  │ • interview_questions (Agent 3 output)               │   │
│  │ • answer_evaluations (Agent 4 output)                │   │
│  │ • career_strategy (Agent 5 output)                   │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                              │
│  EXECUTION FLOW:                                            │
│  ① resume_reviewer_agent → ② ats_optimization_agent →      │
│  ③ interview_question_generator → ④ answer_evaluator →     │
│  ⑤ career_path_advisor_agent                               │
└──────────────────────────┬───────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────┐
│            JSON PARSING & VALIDATION (utils/parser.py)       │
│  • Parse LLM response text to Python dict                    │
│  • Validate against Pydantic models                          │
│  • Handle incomplete/malformed JSON                          │
└──────────────────────────┬───────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────┐
│               SESSION STATE STORAGE (Streamlit)              │
│  • Cache analysis results                                    │
│  • Enable multi-step workflow                               │
│  • Prevent re-processing                                    │
└──────────────────────────────────────────────────────────────┘
```

---

## AGENT ARCHITECTURE

### Overview of All 5 Agents

| Agent # | Name | Role | LLM Config | Input Deps |
|---------|------|------|-----------|-----------|
| ① | Resume Reviewer | Evaluate resume quality & alignment | Temp: 0.3, Tokens: 4000 | resume_text, job_description |
| ② | ATS Agent | Simulate ATS parsing & keyword matching | Temp: 0.3, Tokens: 4000 | resume_text, job_description, resume_feedback |
| ③ | Interview Generator | Create 9 interview questions (3/round) | Temp: 0.5, Tokens: 4000 | job_description, resume_text, ats_feedback |
| ④ | Answer Evaluator | Score interview answers | Temp: 0.3, Tokens: 3000 | interview_questions, interview_answers |
| ⑤ | Career Advisor | Synthesize all feedback into strategy | Temp: 0.4, Tokens: 3500 | All previous outputs |

### Agent Dependency Graph
```
User Input (resume + JD)
    │
    ├─→ Agent ① (Resume Reviewer)
    │       ├─ Input: resume_text, job_description
    │       └─ Output: resume_feedback
    │           │
    │           ▼
    │       Agent ② (ATS Agent)
    │       ├─ Input: resume_text, job_description, resume_feedback
    │       └─ Output: ats_analysis
    │           │
    │           ├────────────────────────────┐
    │           ▼                            ▼
    │       Agent ③ (Interview Gen)    Agent ⑤ (Career Advisor)
    │       ├─ Input: job_desc, resume,    ├─ Input: ALL outputs
    │       │         ats_feedback         ├─ Includes: interview_answers
    │       └─ Output: interview_questions │ (only if provided)
    │           │                          │
    │           ▼                          │
    │       Agent ④ (Answer Evaluator)    │
    │       ├─ Input: questions, answers  │
    │       ├─ Output: evaluations        │
    │       │           │                 │
    │       └───────────┴─────────────────┘
    │
    └─→ FINAL STATE (all agent outputs combined)
```

---

## LLM INTEGRATION

### LLM Provider System (utils/llm_provider.py)

#### Class: `LLMProvider`

```python
class LLMProvider:
    def __init__(self, provider: str = "groq", model: str = None):
        """
        Initialize LLM provider with fallback support
        
        Args:
            provider: "groq" or "google"
            model: Specific model name (overrides .env)
        """
        self.primary_provider = provider  # From .env: LLM_PROVIDER
        self.model = model  # From .env: LLM_MODEL or GROQ_MODEL
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.groq_api_key = os.getenv("GROQ_API_KEY")
```

#### Key Method: `generate_content()`

```python
def generate_content(self, prompt: str, temperature: float = 0.3, max_tokens: int = 1500) -> str:
    """
    Generate content with automatic fallback
    
    Args:
        prompt: The prompt text to send to LLM
        temperature: 0.0 (deterministic) to 1.0 (creative)
        max_tokens: Maximum response length
    
    Returns:
        Response text from LLM
    
    Execution Flow:
        ① Try primary provider (Groq by default)
        ② If fails → Fallback to Google Gemini
        ③ If both fail → Raise error
    """
```

### Temperature & Max Tokens Strategy

```
TEMPERATURE SETTINGS (control randomness/creativity):
├─ 0.3 (Low) → Resume Reviewer, ATS Agent, Answer Evaluator
│             Reason: Need consistent, factual analysis
│
├─ 0.4 (Medium) → Career Advisor
│                Reason: Balance between consistent & creative
│
└─ 0.5 (Medium-High) → Interview Generator
                      Reason: Need diverse, interesting questions

MAX_TOKENS SETTINGS (prevent truncation):
├─ 4000 → Resume Reviewer, ATS Agent, Interview Generator
│         (Complex JSON with detailed arrays)
│
├─ 3500 → Career Advisor
│         (Detailed action plan with multiple sections)
│
└─ 3000 → Answer Evaluator
          (Per-answer evaluation, shorter individual responses)
```

### Groq vs Google Comparison

```
GROQ (Primary)
├─ Model: llama-3.3-70b-versatile
├─ Speed: ~1-2 seconds per request
├─ Cost: FREE (unlimited free tier)
├─ Limit: No quota limit
├─ Reliability: Very reliable
└─ Status: PRIMARY CHOICE

GOOGLE GEMINI (Fallback)
├─ Model: gemini-2.5-flash
├─ Speed: ~2-3 seconds per request
├─ Cost: FREE (20 requests/day limit)
├─ Limit: 20 free requests/day
├─ Reliability: Reliable but quota-limited
└─ Status: FALLBACK ONLY
```

### .env Configuration

```ini
# Primary LLM Provider
LLM_PROVIDER=groq

# Groq Configuration
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile

# Google Fallback Configuration
GEMINI_API_KEY=your_google_api_key_here
LLM_MODEL=gemini-2.5-flash

# Logging
LOG_LEVEL=INFO
```

---

## COMPLETE WORKFLOW WITH INPUTS/OUTPUTS

### End-to-End Flow with Examples

```
STEP 1: USER SUBMITS RESUME & JOB DESCRIPTION
════════════════════════════════════════════════

INPUT:
├─ Resume (PDF/DOCX)
│  └─ [File uploaded to Streamlit]
│     └─ extract_resume_text() parses
│        └─ Returns: resume_text = "John Doe, Python developer..."
│
└─ Job Description (Text)
   └─ User pastes: "Senior Python Engineer at TechCorp..."
      └─ Returns: job_description = "Senior Python Engineer..."

PROCESSING:
├─ extract_resume_text(file_path) in utils/parser.py
│  ├─ If PDF: PyPDF2.PdfReader().pages → extract text
│  ├─ If DOCX: python-docx → extract paragraphs
│  └─ clean_text() → normalize whitespace, remove artifacts
│
└─ job_description directly from user input
   └─ Stored in st.session_state

OUTPUT OF STEP 1:
{
  "resume_text": "JOHN DOE\n\nExperience:\nPython Developer...",
  "job_description": "Senior Python Engineer\nRequirements: Python, SQL..."
}
```

```
STEP 2: WORKFLOW INITIALIZATION
════════════════════════════════

LANGGRAPH SETUP:
├─ Create StateGraph with InterviewState
│  └─ State manages all agent outputs
│
└─ Initialize state with user input:
   {
     "resume_text": "...",
     "job_description": "...",
     "resume_feedback": {},
     "ats_analysis": {},
     "interview_questions": {},
     "answer_evaluations": [],
     "career_strategy": {}
   }

NEXT:
└─ graph.invoke(initial_state) starts execution
```

```
STEP 3: AGENT ① RUNS - RESUME REVIEWER
═════════════════════════════════════════

INPUT TO LLM:
├─ Prompt Template (from prompts/resume_reviewer.txt):
│  """
│  You are an expert resume reviewer. Analyze this resume against the job:
│  
│  RESUME:
│  {resume_text}
│  
│  JOB DESCRIPTION:
│  {job_description}
│  
│  Provide JSON output with:
│  - strengths (array): 3-5 key strengths
│  - weaknesses (array): 2-3 areas to improve
│  - clarity_score (0-100): How well-written
│  - hire_signal: "Strong" / "Conditional" / "Weak"
│  - key_improvements: array of specific changes
│  """
│
├─ Parameters:
│  ├─ model: "llama-3.3-70b-versatile"
│  ├─ temperature: 0.3
│  └─ max_tokens: 4000
│
└─ LLM Call:
   client.models.generate_content(
       model="llama-3.3-70b-versatile",
       contents=prompt,
       config={"temperature": 0.3, "max_output_tokens": 4000}
   )

LLM RESPONSE (RAW TEXT):
{
  "strengths": [
    "Expert Python developer with 8 years experience",
    "Strong SQL database optimization skills",
    "Led successful ML projects at scale"
  ],
  "weaknesses": [
    "Missing Kubernetes experience (required)",
    "No cloud architecture background"
  ],
  "clarity_score": 82,
  "hire_signal": "Conditional",
  "key_improvements": [
    "Add Kubernetes projects to experience section",
    "Include cloud certifications (AWS/GCP)",
    "Expand impact metrics with business results"
  ]
}

PROCESSING:
├─ parse_json_response(response_text)
│  └─ Extract JSON from LLM response
│
└─ Validate against ResumeFeedback Pydantic model
   └─ Ensure all required fields present

STATE UPDATE:
└─ state["resume_feedback"] = {
     "strengths": [...],
     "weaknesses": [...],
     "clarity_score": 82,
     "hire_signal": "Conditional",
     "key_improvements": [...]
   }

OUTPUT OF AGENT ①:
{
  "hire_signal": "Conditional",
  "clarity_score": 82,
  "strengths": 3,
  "weaknesses": 2,
  "improvements_needed": 3
}
```

```
STEP 4: AGENT ② RUNS - ATS OPTIMIZATION
═════════════════════════════════════════

INPUT TO LLM:
├─ Prompt includes:
│  ├─ resume_text (from Step 1)
│  ├─ job_description (from Step 1)
│  └─ resume_feedback (from Agent ①)
│
├─ Prompt Template (from prompts/ats_agent.txt):
│  """
│  You are an ATS specialist. Analyze resume compatibility:
│  
│  RESUME:
│  {resume_text}
│  
│  JOB DESCRIPTION:
│  {job_description}
│  
│  FEEDBACK FROM REVIEWER:
│  {resume_feedback.strengths}
│  {resume_feedback.weaknesses}
│  
│  Provide JSON with:
│  - ats_score (0-100): How well ATS will parse
│  - keywords_matched (array): Found in both resume & JD
│  - keywords_missing (array): In JD but not in resume
│  - formatting_risks (array): ATS parsing issues
│  - recommendations (array): How to improve ATS score
│  """
│
├─ Parameters:
│  ├─ temperature: 0.3 (deterministic)
│  └─ max_tokens: 4000 (detailed analysis)
│
└─ LLM Call to Groq API

LLM RESPONSE:
{
  "ats_score": 68,
  "keywords_matched": [
    "Python",
    "SQL",
    "Machine Learning",
    "Data Analysis",
    "Project Management"
  ],
  "keywords_missing": [
    "Kubernetes",
    "Docker",
    "AWS",
    "CI/CD",
    "Microservices"
  ],
  "formatting_risks": [
    "Complex formatting in experience section",
    "Too many tables detected",
    "Unclear section headers"
  ],
  "recommendations": [
    "Replace tables with bullet points",
    "Add keywords: Kubernetes, Docker, AWS",
    "Use standard section headers (Experience, Skills)",
    "Remove image logos"
  ]
}

STATE UPDATE:
└─ state["ats_analysis"] = {above JSON}

OUTPUT OF AGENT ②:
{
  "ats_score": 68,
  "keywords_matched": 5,
  "keywords_missing": 5,
  "formatting_risks": 3,
  "recommendations": 4
}
```

```
STEP 5: AGENT ③ RUNS - INTERVIEW GENERATOR
════════════════════════════════════════════

INPUT TO LLM:
├─ Prompt includes:
│  ├─ job_description (from Step 1)
│  ├─ resume_text (from Step 1)
│  ├─ resume_feedback.strengths (from Agent ①)
│  └─ ats_analysis.keywords_missing (from Agent ②)
│
├─ Prompt Template (from prompts/interview_agent.txt):
│  """
│  Generate exactly 9 interview questions for this role:
│  EXACTLY 3 questions per round (3 rounds total).
│  
│  JOB DESCRIPTION:
│  {job_description}
│  
│  CANDIDATE RESUME STRENGTHS:
│  {resume_feedback.strengths}
│  
│  CANDIDATE SKILL GAPS:
│  {ats_analysis.keywords_missing}
│  
│  ROUND 1: BEHAVIORAL & BACKGROUND (3 questions)
│  - Questions about their background and experience
│  - Why they're interested in this role
│  
│  ROUND 2: TECHNICAL DEEP-DIVE (3 questions)
│  - Technical problem-solving
│  - Hands-on experience with job requirements
│  
│  ROUND 3: SITUATIONAL & ROLE-SPECIFIC (3 questions)
│  - How they handle challenges
│  - Company culture fit
│  
│  Format as JSON with structure:
│  {
│    "round_1_behavioral": [
│      {
│        "question": "...",
│        "question_type": "behavioral",
│        "focus_area": "...",
│        "difficulty": "Easy/Medium/Hard"
│      },
│      ...
│    ],
│    "round_2_technical": [...],
│    "round_3_situational": [...]
│  }
│  """
│
├─ Parameters:
│  ├─ temperature: 0.5 (more creative, diverse questions)
│  └─ max_tokens: 4000
│
└─ LLM Call to Groq API

LLM RESPONSE:
{
  "round_1_behavioral": [
    {
      "question": "Tell me about your most challenging project and how you overcame obstacles",
      "question_type": "behavioral",
      "focus_area": "Problem-solving & resilience",
      "difficulty": "Medium"
    },
    {
      "question": "Why are you interested in this Senior Python Engineer role at TechCorp?",
      "question_type": "behavioral",
      "focus_area": "Motivation & culture fit",
      "difficulty": "Easy"
    },
    {
      "question": "How do you approach learning new technologies?",
      "question_type": "behavioral",
      "focus_area": "Learning ability",
      "difficulty": "Medium"
    }
  ],
  "round_2_technical": [
    {
      "question": "Design a system to handle 1M requests/second. Walk through your architecture.",
      "question_type": "technical",
      "focus_area": "System design & scalability",
      "difficulty": "Hard"
    },
    {
      "question": "Explain the difference between Docker and Kubernetes and when to use each",
      "question_type": "technical",
      "focus_area": "Containerization (SKILL GAP)",
      "difficulty": "Hard"
    },
    {
      "question": "Write pseudocode for a SQL query to find duplicate records",
      "question_type": "technical",
      "focus_area": "Database skills",
      "difficulty": "Medium"
    }
  ],
  "round_3_situational": [
    {
      "question": "How would you handle disagreement with a team lead?",
      "question_type": "situational",
      "focus_area": "Communication & teamwork",
      "difficulty": "Medium"
    },
    {
      "question": "You discover a critical bug in production. Walk me through your response.",
      "question_type": "situational",
      "focus_area": "Crisis management",
      "difficulty": "Hard"
    },
    {
      "question": "How do you balance technical debt vs new feature development?",
      "question_type": "situational",
      "focus_area": "Decision-making",
      "difficulty": "Medium"
    }
  ]
}

STATE UPDATE:
└─ state["interview_questions"] = {above JSON}

OUTPUT OF AGENT ③:
{
  "total_questions": 9,
  "round_1_count": 3,
  "round_2_count": 3,
  "round_3_count": 3,
  "skill_gap_questions": 1  // Docker/Kubernetes question
}
```

```
STEP 6: USER PROVIDES INTERVIEW ANSWERS
════════════════════════════════════════

USER INPUT (in Streamlit UI):

Round 1 Answers:
├─ Q1 Answer: "I led a project to migrate legacy system to microservices..."
├─ Q2 Answer: "I'm excited about TechCorp because of your innovation in AI..."
└─ Q3 Answer: "I learn by doing, reading docs, and collaborating with seniors..."

Round 2 Answers:
├─ Q4 Answer: "I'd use load balancing with caching and database replication..."
├─ Q5 Answer: "Docker is for containerizing apps, Kubernetes orchestrates them..."
└─ Q6 Answer: "I'd use GROUP BY with HAVING clause to find duplicates..."

Round 3 Answers:
├─ Q7 Answer: "I'd listen respectfully and discuss data-driven approach..."
├─ Q8 Answer: "I'd immediately alert team, create incident ticket, hotfix..."
└─ Q9 Answer: "Balance by measuring technical debt impact, prioritizing high-ROI..."

PROCESSING:
├─ Convert to dict:
│  {
│    0: "I led a project...",
│    1: "I'm excited about...",
│    ...
│    8: "Balance by measuring..."
│  }
│
└─ Store: st.session_state.interview_answers = {...}
   └─ Ready for Agent ④
```

```
STEP 7: AGENT ④ RUNS - ANSWER EVALUATOR
═════════════════════════════════════════

INPUT TO LLM (per each answer):
├─ For Answer #0:
│  Prompt:
│  """
│  Evaluate this interview answer:
│  
│  QUESTION: "Tell me about your most challenging project..."
│  ANSWER: "I led a project to migrate legacy system..."
│  
│  Score on these dimensions (0-100):
│  1. DEPTH: How detailed/insightful is the answer?
│  2. CLARITY: How well-explained?
│  3. RELEVANCE: Does it answer the question?
│  
│  Provide JSON:
│  {
│    "depth_score": number,
│    "clarity_score": number,
│    "relevance_score": number,
│    "strengths": ["What they did well"],
│    "weaknesses": ["What could improve"],
│    "follow_up_needed": boolean
│  }
│  """
│
├─ Parameters:
│  ├─ temperature: 0.3 (objective scoring)
│  └─ max_tokens: 3000
│
└─ LLM Call (called 9 times, once per answer)

LLM RESPONSES (9 evaluations):
[
  {
    "question_index": 0,
    "question": "Tell me about your most challenging project...",
    "answer": "I led a project to migrate legacy system...",
    "depth_score": 78,
    "clarity_score": 82,
    "relevance_score": 85,
    "strengths": [
      "Clear project description",
      "Good explanation of challenges",
      "Showed problem-solving approach"
    ],
    "weaknesses": [
      "Could quantify impact with metrics",
      "Missing mention of team collaboration"
    ],
    "follow_up_needed": false
  },
  {
    "question_index": 1,
    "question": "Why are you interested in this role?",
    "answer": "I'm excited about TechCorp...",
    "depth_score": 70,
    "clarity_score": 80,
    "relevance_score": 88,
    "strengths": [
      "Good company knowledge",
      "Clear motivation"
    ],
    "weaknesses": [
      "Could mention specific role responsibilities",
      "Could tie more to personal goals"
    ],
    "follow_up_needed": false
  },
  // ... 7 more evaluations
]

STATE UPDATE:
└─ state["answer_evaluations"] = [above list]

OUTPUT OF AGENT ④:
{
  "total_evaluated": 9,
  "average_depth_score": 75,
  "average_clarity_score": 79,
  "average_relevance_score": 82,
  "follow_ups_needed": 2
}
```

```
STEP 8: AGENT ⑤ RUNS - CAREER ADVISOR
══════════════════════════════════════

INPUT TO LLM:
├─ Synthesis of ALL previous outputs:
│  ├─ resume_feedback from Agent ①
│  ├─ ats_analysis from Agent ②
│  ├─ interview_questions from Agent ③
│  ├─ answer_evaluations from Agent ④
│  ├─ job_description (original)
│  └─ resume_text (original)
│
├─ Prompt Template (from prompts/career_advisor.txt):
│  """
│  You are a career coach. Synthesize all feedback into actionable strategy.
│  
│  RESUME FEEDBACK:
│  Hire Signal: {resume_feedback.hire_signal}
│  Clarity: {resume_feedback.clarity_score}/100
│  Strengths: {resume_feedback.strengths}
│  Gaps: {resume_feedback.weaknesses}
│  
│  ATS ANALYSIS:
│  Score: {ats_analysis.ats_score}/100
│  Missing Keywords: {ats_analysis.keywords_missing}
│  
│  INTERVIEW PERFORMANCE:
│  Average Depth: {avg depth score}/100
│  Average Clarity: {avg clarity score}/100
│  Average Relevance: {avg relevance score}/100
│  
│  TARGET ROLE:
│  {job_description}
│  
│  Provide comprehensive JSON:
│  {
│    "readiness_score": overall readiness 0-100,
│    "timeline_to_ready": "X weeks/months",
│    "top_strengths": [3 key strengths for this role],
│    "top_gaps": [3 critical gaps to address],
│    "action_plan": [
│      {
│        "priority": "HIGH/MEDIUM/LOW",
│        "action": "specific action",
│        "timeline": "timeframe",
│        "resources": ["resources needed"],
│        "expected_impact": "how it helps"
│      }
│    ],
│    "long_term_path": "career growth trajectory",
│    "interview_feedback_summary": "how interview went"
│  }
│  """
│
├─ Parameters:
│  ├─ temperature: 0.4 (balanced)
│  └─ max_tokens: 3500
│
└─ LLM Call to Groq API

LLM RESPONSE:
{
  "readiness_score": 62,
  "timeline_to_ready": "8-10 weeks",
  "top_strengths": [
    "Deep Python expertise with 8+ years experience",
    "Strong project leadership and team management",
    "Excellent problem-solving and system design skills"
  ],
  "top_gaps": [
    "Kubernetes and container orchestration (CRITICAL)",
    "Cloud architecture (AWS/GCP) experience",
    "Microservices design patterns"
  ],
  "action_plan": [
    {
      "priority": "HIGH",
      "action": "Complete Kubernetes certification course",
      "timeline": "3-4 weeks",
      "resources": [
        "Udemy 'Kubernetes for Developers'",
        "Official Kubernetes documentation",
        "Hands-on K8s project"
      ],
      "expected_impact": "Bridge critical skill gap, improve ATS score 20 points"
    },
    {
      "priority": "HIGH",
      "action": "Learn AWS architecture and get AWS Solutions Architect cert",
      "timeline": "4-5 weeks",
      "resources": [
        "AWS Developer Associate course",
        "AWS hands-on labs",
        "EC2, RDS, S3 projects"
      ],
      "expected_impact": "Add cloud experience, improve readiness to 75+"
    },
    {
      "priority": "MEDIUM",
      "action": "Build microservices project using Spring Boot + Kubernetes",
      "timeline": "3-4 weeks (parallel with courses)",
      "resources": [
        "Personal GitHub repo",
        "Docker + Kubernetes",
        "API design principles"
      ],
      "expected_impact": "Demonstrate practical skills, create portfolio piece"
    },
    {
      "priority": "MEDIUM",
      "action": "Update resume with new projects and learnings",
      "timeline": "1-2 weeks (after projects)",
      "resources": [
        "Resume templates",
        "Quantified metrics from projects"
      ],
      "expected_impact": "ATS score 85+, better hiring signal"
    }
  ],
  "long_term_path": "Move from Senior Python Engineer to Staff Engineer/Principal Engineer by building expertise in distributed systems, cloud architecture, and team leadership",
  "interview_feedback_summary": "Strong communication and problem-solving skills. Good understanding of fundamentals. Interview answers showed good depth on Python/databases but lacked specific Kubernetes/cloud knowledge. Overall well-prepared but needs skill gap work."
}

STATE UPDATE:
└─ state["career_strategy"] = {above JSON}

FINAL STATE:
{
  "resume_text": "...",
  "job_description": "...",
  "resume_feedback": {...},
  "ats_analysis": {...},
  "interview_questions": {...},
  "answer_evaluations": [...],
  "career_strategy": {...}
}

OUTPUT OF AGENT ⑤:
{
  "readiness_score": 62,
  "timeline_weeks": 8,
  "gap_areas": 3,
  "action_items": 4,
  "next_step": "Start Kubernetes course immediately"
}
```

```
STEP 9: RESULTS DISPLAYED TO USER
══════════════════════════════════

STREAMLIT RENDERS:
├─ Tab 1: Resume Review
│  ├─ Hire Signal: Conditional ✓
│  ├─ Clarity Score: 82/100
│  ├─ Strengths (3)
│  └─ Areas to Improve (2)
│
├─ Tab 2: ATS Optimization
│  ├─ ATS Score: 68/100
│  ├─ Keywords Matched: 5
│  ├─ Keywords Missing: 5 (with specific list)
│  └─ Recommendations: 4 action items
│
├─ Tab 3: Interview Performance
│  ├─ Avg Depth: 75/100
│  ├─ Avg Clarity: 79/100
│  ├─ Avg Relevance: 82/100
│  └─ Per-Question Breakdown (9 questions)
│
├─ Tab 4: Answer Feedback
│  ├─ Detailed scoring for each answer
│  ├─ Strengths & weaknesses per answer
│  └─ Follow-up recommendations
│
└─ Tab 5: Career Strategy
   ├─ Readiness Score: 62/100
   ├─ Timeline: 8-10 weeks
   ├─ Top Strengths (3)
   ├─ Top Gaps (3)
   ├─ Action Plan (4 items with timelines)
   └─ Long-term Career Path

USER SEES:
└─ Complete analysis of resume, skills, interview performance,
   and personalized roadmap to land the job
```

---

## AGENT-BY-AGENT DETAILS

### AGENT ① - Resume Reviewer

```
FILE: agents/resume_reviewer.py

FUNCTION: resume_reviewer_agent(state: dict) → dict

INPUTS:
├─ state["resume_text"]: Full text of resume (extracted from PDF/DOCX)
└─ state["job_description"]: Job description text from user

PROCESS:
├─ Load prompt from: prompts/resume_reviewer.txt
├─ Inject resume_text and job_description using string replacement
├─ Create LLM provider: llm = get_llm_provider()
├─ Call: llm.generate_content(prompt, temperature=0.3, max_tokens=4000)
├─ Parse JSON response: parse_json_response(response_text)
└─ Validate with Pydantic model: ResumeFeedback(**parsed_json)

OUTPUTS:
state["resume_feedback"] = {
  "strengths": list[str],
  "weaknesses": list[str],
  "clarity_score": int (0-100),
  "hire_signal": str (Strong|Conditional|Weak),
  "key_improvements": list[str]
}

PROMPT TEMPLATE:
"You are an expert resume reviewer. Analyze this resume against the job description.
 Provide JSON with: strengths, weaknesses, clarity_score, hire_signal, key_improvements"

ERROR HANDLING:
├─ If JSON parse fails: Retry with enhanced fallback parsing
├─ If validation fails: Log error and return empty feedback
└─ If LLM fails: Fallback to Google Gemini, then raise error
```

### AGENT ② - ATS Optimization

```
FILE: agents/ats_agent.py

FUNCTION: ats_optimization_agent(state: dict) → dict

INPUTS:
├─ state["resume_text"]
├─ state["job_description"]
└─ state["resume_feedback"] (from Agent ①)

PROCESS:
├─ Load prompt: prompts/ats_agent.txt
├─ Include resume_feedback.strengths/weaknesses in prompt
├─ Generate via LLM: temperature=0.3, max_tokens=4000
├─ Parse JSON with fallback strategies
└─ Validate with ATSAnalysis Pydantic model

OUTPUTS:
state["ats_analysis"] = {
  "ats_score": int (0-100),
  "keywords_matched": list[str],
  "keywords_missing": list[str],
  "formatting_risks": list[str],
  "recommendations": list[str]
}

SPECIAL LOGIC:
├─ Extract keywords from job description
├─ Find exact matches in resume
├─ Simulate ATS parsing (check for complex formatting)
└─ Provide specific keyword replacement suggestions

DEPENDENCIES:
└─ Requires resume_feedback from Agent ① to be complete
```

### AGENT ③ - Interview Generator

```
FILE: agents/interview_agent.py

FUNCTION: interview_question_generator(state: dict) → dict

INPUTS:
├─ state["job_description"]
├─ state["resume_text"]
├─ state["ats_analysis"] (missing keywords list)
└─ (optional) state["resume_feedback"] (strengths/gaps)

PROCESS:
├─ Load prompt: prompts/interview_agent.txt
├─ Inject job requirements and candidate profile
├─ LLM call: temperature=0.5 (more creative), max_tokens=4000
├─ CRITICAL: Ensure exactly 3 questions per round × 3 rounds = 9 total
├─ Parse and validate each question has required fields
└─ Organize by round

OUTPUTS:
state["interview_questions"] = {
  "round_1_behavioral": [
    {"question": str, "question_type": str, "focus_area": str, "difficulty": str},
    ... (exactly 3)
  ],
  "round_2_technical": [...],  (exactly 3)
  "round_3_situational": [...]  (exactly 3)
}

STRUCTURED FORMAT:
Round 1: Behavioral & Background
├─ Questions about career journey
├─ Motivation for role/company
└─ Problem-solving approach

Round 2: Technical Deep-Dive
├─ System design questions
├─ Technical skill verification
└─ Hands-on problem scenarios

Round 3: Situational & Role-Specific
├─ How they handle challenges
├─ Team collaboration
└─ Company culture alignment

SMART FEATURES:
├─ Include questions targeting skill gaps (from ats_analysis)
├─ Tailor difficulty to resume level
├─ Mix question types (technical, behavioral, situational)
└─ Ensure comprehensive coverage of job requirements
```

### AGENT ④ - Answer Evaluator

```
FILE: agents/answer_evaluator.py

FUNCTION: answer_evaluator_agent(state: dict) → dict

INPUTS:
├─ state["interview_questions"] (from Agent ③)
├─ state["interview_answers"] (dict: {index: answer_text})
└─ state["job_description"] (for context)

PROCESS:
├─ Check if interview_answers exist
├─ For EACH answer (loop through 9):
│  ├─ Get corresponding question
│  ├─ Create evaluation prompt
│  ├─ LLM call: temperature=0.3, max_tokens=3000
│  ├─ Parse response as AnswerEvaluation
│  └─ Append to evaluations list
└─ Return list of 9 evaluations

OUTPUTS:
state["answer_evaluations"] = [
  {
    "question_index": 0,
    "question": str,
    "answer": str,
    "depth_score": int (0-100),
    "clarity_score": int (0-100),
    "relevance_score": int (0-100),
    "strengths": list[str],
    "weaknesses": list[str],
    "follow_up_needed": bool
  },
  ... (9 total)
]

EVALUATION DIMENSIONS:
├─ DEPTH: How thorough/insightful? (Shows deep thinking)
├─ CLARITY: How well-explained? (Interviewer understands)
└─ RELEVANCE: Does it answer the question? (On-topic)

SKIPPING LOGIC:
├─ If no answers provided: Skip (log warning)
└─ If incomplete answers: Evaluate what's provided

DEPENDENCIES:
├─ Requires interview_questions from Agent ③
└─ Requires interview_answers from user input
```

### AGENT ⑤ - Career Advisor

```
FILE: agents/career_advisor.py

FUNCTION: career_path_advisor_agent(state: dict) → dict

INPUTS:
├─ state["resume_text"]
├─ state["job_description"]
├─ state["resume_feedback"] (from Agent ①)
├─ state["ats_analysis"] (from Agent ②)
├─ state["interview_questions"] (from Agent ③)
├─ state["answer_evaluations"] (from Agent ④, if exists)
└─ state["career_strategy"] (previous run, if exists)

PROCESS:
├─ Synthesize insights from all agents
├─ Create comprehensive prompt with all context
├─ LLM call: temperature=0.4, max_tokens=3500
├─ Parse as CareerStrategy JSON
└─ Create actionable recommendations

OUTPUTS:
state["career_strategy"] = {
  "readiness_score": int (0-100),
  "timeline_to_ready": str (e.g., "6-8 weeks"),
  "top_strengths": list[str] (3 items),
  "top_gaps": list[str] (3 items),
  "action_plan": [
    {
      "priority": str (HIGH|MEDIUM|LOW),
      "action": str (specific action),
      "timeline": str (timeframe),
      "resources": list[str] (learning resources),
      "expected_impact": str (how it helps)
    },
    ... (typically 4-5 actions)
  ],
  "long_term_path": str (career trajectory),
  "interview_feedback_summary": str (how interview went)
}

READINESS SCORE FORMULA:
├─ Base: 50 points
├─ +10 for Conditional/Strong hire signal from resume
├─ +15 if ATS score > 70
├─ +10 if interview answers average > 75 (if evaluated)
└─ -5 for each critical skill gap

TIMELINE CALCULATION:
├─ Number of HIGH priority items × 2-3 weeks
├─ Plus MEDIUM priority items × 1-2 weeks
├─ Result: total weeks to implement action plan

DEPENDENCIES:
├─ Calls last (all other agents must complete first)
└─ Works with or without answer_evaluations
```

---

## DATA FLOW DIAGRAMS

### Complete Data Flow Map

```
                    ┌─────────────────────────────┐
                    │   USER INTERACTION          │
                    │   (Streamlit UI)            │
                    │                             │
                    │  1. Upload Resume           │
                    │  2. Paste Job Description   │
                    │  3. Review Generated Q's    │
                    │  4. Answer Interview Q's    │
                    │  5. View Results            │
                    └──────────────┬──────────────┘
                                   │
                                   ▼
                    ┌─────────────────────────────┐
                    │  TEXT EXTRACTION            │
                    │  (utils/parser.py)          │
                    │                             │
                    │  extract_resume_text()      │
                    │  └─ PDF/DOCX → raw text    │
                    │                             │
                    │  clean_text()               │
                    │  └─ Normalize whitespace    │
                    └──────────────┬──────────────┘
                                   │
              ┌────────────────────┴────────────────────┐
              │                                         │
              ▼                                         ▼
    ┌─────────────────────┐              ┌─────────────────────┐
    │ resume_text         │              │ job_description     │
    │ (preprocessed)      │              │ (raw user input)    │
    └─────────────┬───────┘              └────────────┬────────┘
                  │                                    │
                  │                  ┌─────────────────┴────────────────┐
                  │                  │                                  │
                  │                  ▼                                  ▼
                  │        ┌─────────────────────┐        ┌─────────────────────┐
                  │        │ AGENT ① RUNS        │        │ AGENT ② RUNS        │
                  │        │ Resume Reviewer     │        │ ATS Agent           │
                  │        │                     │        │                     │
                  │        │ Input: resume_text, │        │ Input: resume_text, │
                  │        │         job_desc    │        │         job_desc,   │
                  │        │                     │        │         feedback①   │
                  │        │ LLM: Groq (0.3T)    │        │                     │
                  │        │ Tokens: 4000        │        │ LLM: Groq (0.3T)    │
                  │        │                     │        │ Tokens: 4000        │
                  │        │ Output:             │        │                     │
                  │        │ resume_feedback{}   │        │ Output:             │
                  │        └──────────┬──────────┘        │ ats_analysis{}      │
                  │                   │                   └──────────┬──────────┘
                  │                   │                             │
                  │                   └─────────────────┬───────────┘
                  │                                     │
                  │              ┌──────────────────────┴──────────────────────┐
                  │              │                                             │
                  │              ▼                                             ▼
                  │    ┌─────────────────────┐                   ┌─────────────────────┐
                  │    │ AGENT ③ RUNS        │                   │ AGENT ④ (Optional)  │
                  │    │ Interview Gen       │                   │ Answer Evaluator    │
                  │    │                     │                   │                     │
                  │    │ Input: job_desc,    │                   │ Input: questions③, │
                  │    │         resume_text,│                   │         user_answers│
                  │    │         ats②        │                   │                     │
                  │    │                     │                   │ LLM: Groq (0.3T)    │
                  │    │ LLM: Groq (0.5T)    │                   │ Tokens: 3000        │
                  │    │ Tokens: 4000        │                   │                     │
                  │    │                     │                   │ Output:             │
                  │    │ Output:             │                   │ answer_evaluations[]│
                  │    │ interview_questions │                   │                     │
                  │    └──────────┬──────────┘                   └──────────┬──────────┘
                  │               │                                          │
                  │               └──────────────────┬───────────────────────┘
                  │                                  │
                  │                                  ▼
                  │                     ┌─────────────────────┐
                  │                     │ AGENT ⑤ RUNS        │
                  │                     │ Career Advisor      │
                  │                     │                     │
                  │                     │ Input: ALL outputs  │
                  │                     │         from ①②③④  │
                  │                     │                     │
                  │                     │ LLM: Groq (0.4T)    │
                  │                     │ Tokens: 3500        │
                  │                     │                     │
                  │                     │ Output:             │
                  │                     │ career_strategy{}   │
                  └─────────────────────┤                     │
                                        └──────────┬──────────┘
                                                   │
                                                   ▼
                        ┌──────────────────────────────────────────┐
                        │  FINAL STATE                             │
                        │  (All agent outputs combined)            │
                        │                                          │
                        │  resume_feedback{}                       │
                        │  ats_analysis{}                          │
                        │  interview_questions{}                   │
                        │  answer_evaluations[]                    │
                        │  career_strategy{}                       │
                        └──────────────┬───────────────────────────┘
                                       │
                                       ▼
                        ┌──────────────────────────────────────────┐
                        │  SESSION STATE STORAGE                   │
                        │  (st.session_state)                      │
                        │                                          │
                        │  Cache all results for display           │
                        │  Enable multi-step workflow              │
                        │  Persist across reruns                   │
                        └──────────────┬───────────────────────────┘
                                       │
                                       ▼
                        ┌──────────────────────────────────────────┐
                        │  STREAMLIT DISPLAY                       │
                        │                                          │
                        │  Tab 1: Resume Review                    │
                        │  Tab 2: ATS Optimization                 │
                        │  Tab 3: Interview Performance            │
                        │  Tab 4: Answer Feedback                  │
                        │  Tab 5: Career Strategy                  │
                        └──────────────────────────────────────────┘
```

### LLM Call Chain

```
                    START: run_workflow()
                          │
                          ▼
                    ┌───────────────────┐
                    │ LangGraph Invoked │
                    │ StateGraph.invoke │
                    └─────────┬─────────┘
                              │
                    ┌─────────┴─────────┐
                    │                   │
                    ▼                   ▼
           ┌──────────────────┐   ┌──────────────────┐
           │ Agent ① LLM Call │   │                  │
           │ ─────────────────│   │                  │
           │ Groq API         │   │                  │
           │ Model: llama-3.3 │   │ 2-3 seconds      │
           │ Prompt: prompt① │   │                  │
           │ Temp: 0.3        │   │                  │
           │ Max: 4000        │   │                  │
           │                  │   │                  │
           │ Response:        │   │                  │
           │ {JSON}→Parsed    │   │                  │
           └────────┬─────────┘   │                  │
                    │             │                  │
                    └─────┬───────┘                  │
                          │                          │
                          ▼                          │
                  resume_feedback{}                  │
                          │                          │
                          ▼                          │
             ┌──────────────────────────┐           │
             │ Agent ② LLM Call         │           │
             │ ──────────────────────── │           │
             │ Same as Agent ①          │           │
             │ (uses resume_feedback)   │           │
             │                          │           │
             │ Response:                │           │
             │ {JSON}→Parsed            │           │
             └────────┬─────────────────┘           │
                      │                              │
                      ▼                              │
              ats_analysis{}                        │
                      │                              │
        ┌─────────────┴──────────────┐              │
        │                            │              │
        ▼                            ▼              │
 ┌─────────────────┐        ┌─────────────────┐    │
 │Agent ③ LLM Call │        │  User provides  │    │
 │─────────────────│        │  interview      │    │
 │ Temp: 0.5       │        │  answers        │    │
 │ (more creative) │        │                 │    │
 │                 │        │  (Stored in     │    │
 │ Response:       │        │   session_state)│    │
 │ 9 Questions     │        │                 │    │
 │ {JSON}→Parsed   │        └────────┬────────┘    │
 └────────┬────────┘                 │             │
          │                          │             │
          └──────────────┬───────────┘             │
                         │                         │
        ┌────────────────┴──────────────────┐     │
        │                                   │     │
        ▼                                   ▼     │
 ┌──────────────────┐          ┌──────────────────────┐
 │ Agent ④ LLM Call │          │                      │
 │ ──────────────── │          │                      │
 │ Loop: 9 times    │          │ (Agent ④ skipped    │
 │ (per answer)     │          │  if no answers)     │
 │                  │          │                      │
 │ For each:        │          └──────────────────────┘
 │ Evaluate answer  │
 │ Score: D,C,R     │
 │                  │
 │ Response×9:      │
 │ {JSON}→Parsed    │
 └────────┬─────────┘
          │
          ▼
 answer_evaluations[]
          │
          ▼
   ┌─────────────────────────────────────┐
   │ Agent ⑤ LLM Call                    │
   │ ─────────────────────────────────── │
   │ Input: ALL previous outputs         │
   │ (5000+ tokens of context!)          │
   │                                     │
   │ Temp: 0.4 (balanced)                │
   │ Max: 3500 (largest output)          │
   │                                     │
   │ Response:                           │
   │ career_strategy{} with action plan  │
   │ {JSON}→Parsed & validated           │
   └────────┬────────────────────────────┘
            │
            ▼
      WORKFLOW COMPLETE
            │
            ▼
     Final state returned
     to Streamlit for display
```

---

## API CALLS & PROMPTING

### LLM Provider API Details

#### Groq API Call Structure

```python
from groq import Groq

client = Groq(api_key="gsk_...")

response = client.chat.completions.create(
    model="llama-3.3-70b-versatile",
    messages=[
        {
            "role": "user",
            "content": prompt_text  # Full prompt with context
        }
    ],
    temperature=0.3,
    max_tokens=4000,
)

response_text = response.choices[0].message.content
# response_text contains the LLM's JSON response
```

#### Google Gemini API Call Structure

```python
from google import genai

client = genai.Client(api_key="AIza...")

response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents=prompt_text,  # Full prompt with context
    config={
        "temperature": 0.3,
        "max_output_tokens": 4000,
    }
)

response_text = response.text
# response_text contains the LLM's JSON response
```

### Example Prompt for Agent ①

```
PROMPT SENT TO LLM:
═══════════════════

You are an expert resume reviewer and hiring consultant.
Analyze the provided resume against the job description.
Provide constructive, detailed feedback.

RESUME:
───────
JOHN DOE
Email: john@example.com | LinkedIn: linkedin.com/in/john

EXPERIENCE:
Senior Python Developer at TechCorp (2020-Present)
• Led migration of monolithic system to microservices
• Managed team of 3 developers
• Improved API latency by 40% through optimization
• Technologies: Python, FastAPI, PostgreSQL, Docker

...more resume content...

JOB DESCRIPTION:
────────────────
Senior Python Engineer at MegaCorp

Requirements:
• 5+ years Python development (CANDIDATE HAS 8)
• System design and microservices (CANDIDATE HAS)
• SQL database optimization (CANDIDATE HAS)
• Kubernetes experience (CANDIDATE MISSING) ← SKILL GAP
• AWS/GCP cloud architecture (CANDIDATE MISSING) ← SKILL GAP
• Agile/Scrum methodology (CANDIDATE HAS)

Responsibilities:
• Design and implement scalable systems
• Lead technical discussions
• Mentor junior developers
• Contribute to architecture decisions

ANALYSIS:
─────────
Compare resume against job description.
Identify alignment and gaps.

REQUIRED JSON OUTPUT:
{
  "strengths": ["strength1", "strength2", ...],
  "weaknesses": ["gap1", "gap2", ...],
  "clarity_score": <0-100>,
  "hire_signal": "<Strong|Conditional|Weak>",
  "key_improvements": [...]
}
```

### Response Processing Pipeline

```
LLM RESPONSE (Raw Text):
{
  "strengths": [
    "Expert Python developer with 8 years experience",
    "Strong microservices architecture background",
    "Proven team leadership"
  ],
  "weaknesses": [
    "No Kubernetes experience (critical requirement)",
    "Missing cloud platform certifications"
  ],
  "clarity_score": 85,
  "hire_signal": "Conditional",
  "key_improvements": [
    "Add Kubernetes projects to experience",
    "Include AWS/GCP certifications",
    "Quantify business impact of improvements"
  ]
}

                    │
                    ▼

PARSING (utils/parser.py):
├─ Try direct JSON parsing
│  └─ json.loads(response_text)
│
├─ If fails: Try markdown code block extraction
│  └─ Find ```json ... ``` blocks
│
├─ If fails: Try boundary detection
│  └─ Find first { and last } and extract
│
└─ If all fail: Raise detailed error

                    │
                    ▼

VALIDATED DICT:
{
  "strengths": [...],
  "weaknesses": [...],
  ...
}

                    │
                    ▼

PYDANTIC VALIDATION:
ResumeFeedback(
  strengths=["Expert Python...", ...],
  weaknesses=["No Kubernetes...", ...],
  ...
).model_dump()

                    │
                    ▼

STORED IN STATE:
state["resume_feedback"] = {above dict}
```

---

## SUMMARY TABLE

### All Agents at a Glance

| Component | Agent ① | Agent ② | Agent ③ | Agent ④ | Agent ⑤ |
|-----------|---------|---------|---------|---------|---------|
| **Name** | Resume Reviewer | ATS Agent | Interview Generator | Answer Evaluator | Career Advisor |
| **File** | resume_reviewer.py | ats_agent.py | interview_agent.py | answer_evaluator.py | career_advisor.py |
| **LLM Temp** | 0.3 | 0.3 | 0.5 | 0.3 | 0.4 |
| **Max Tokens** | 4000 | 4000 | 4000 | 3000 | 3500 |
| **Execution Order** | 1st | 2nd | 3rd | 4th (optional) | 5th |
| **Dependencies** | resume_text, job_desc | outputs① | outputs① ② | outputs③ | all outputs |
| **Output Count** | 1 dict | 1 dict | 1 dict with 3 arrays | array of 9 dicts | 1 dict |
| **Prompt File** | resume_reviewer.txt | ats_agent.txt | interview_agent.txt | internal | career_advisor.txt |

### Input/Output Summary

```
WORKFLOW INPUT:
├─ resume_text (string) - extracted from PDF/DOCX
├─ job_description (string) - user pasted text
└─ interview_answers (dict, optional) - {index: answer_text}

INTERMEDIATE OUTPUTS:
├─ Agent ①: resume_feedback{} 
├─ Agent ②: ats_analysis{}
├─ Agent ③: interview_questions{round_1, round_2, round_3}
└─ Agent ④: answer_evaluations[] (if answers provided)

FINAL OUTPUT:
└─ career_strategy{}
   ├─ readiness_score
   ├─ timeline_to_ready
   ├─ top_strengths
   ├─ top_gaps
   ├─ action_plan[]
   └─ long_term_path

DISPLAY OUTPUT:
├─ 5 tabs in Streamlit UI
├─ Each agent's output formatted for readability
└─ Interactive results with expandable sections
```

---

## WORKFLOW COMPLETION

This document covers:
✅ Overall system architecture
✅ Agent architecture and roles
✅ LLM integration and API calls
✅ Complete data flow with concrete examples
✅ Agent-by-agent operational details
✅ Data flow diagrams
✅ Prompting strategies
✅ Input/output specifications

**The SmartResume workflow is a sophisticated multi-agent system that leverages LLMs to provide comprehensive interview coaching through resume analysis, ATS optimization, interview practice, and personalized career strategy.**
