# 🎯 Smart Resume & Interview Coach

A multi-agent AI system that simulates a structured hiring process by independently analyzing a candidate's resume, ATS compatibility, interview readiness, and long-term career trajectory — and synthesizing these signals into actionable, role-aligned career guidance.

## System Philosophy

**No chatbots. No guesswork. Controlled agent flow.**

This system emphasizes:
- **Explainability** - Every signal is traced to specific evidence
- **Deterministic orchestration** - Fixed agent sequence, no loops
- **Real-world hiring logic** - Based on actual hiring processes
- **Measurable output** - Scores, signals, and concrete next steps

## 🤖 5-Agent Architecture

### 1️⃣ Resume Reviewer Agent
Evaluates clarity, impact, seniority alignment
- **Outputs:** Strengths, weaknesses, red flags, hire signal
- **Scores:** Clarity (0-100), Impact (0-100)

### 2️⃣ ATS Optimization Agent
Simulates ATS parsing, checks keyword coverage, detects formatting risks
- **Outputs:** ATS score, missing keywords, formatting recommendations
- **Scope:** Real-world ATS compatibility assessment

### 3️⃣ Interview Question Generator
Creates role-specific, scenario-based questions across 3 rounds
- **Rounds:**
  - Round 1: Behavioral & Background (4-5 questions)
  - Round 2: Technical Deep-Dive (4-5 questions)
  - Round 3: Situational & Role-Specific (3-4 questions)
- **Focus:** Targets identified resume weaknesses

### 4️⃣ Answer Evaluator Agent
Scores candidate answers on depth, clarity, relevance
- **Outputs:** Dimension-wise scores, hire signal, feedback
- **Depth Scoring:** Detects shallow reasoning and missing context

### 5️⃣ Career Path Advisor Agent
Synthesizes all signals into actionable career strategy
- **Outputs:**
  - Career readiness score (0-100)
  - Next 2-3 realistic roles
  - Skill gaps prioritized by criticality
  - 30/90/180-day roadmap
  - Timeline to role-ready competency

## 🏗️ Architecture Overview

```
Streamlit UI
   ↓
LangGraph Orchestrator (Deterministic State Machine)
   ↓
Resume Reviewer Agent
   ↓
ATS Optimization Agent
   ↓
Interview Question Generator
   ↓
Answer Evaluator Agent
   ↓
Career Path Advisor Agent
   ↓
Structured JSON Output → Streamlit Results UI
```

## 📁 Project Structure

```
smart-resume-coach/
│
├── app.py                  # Streamlit UI
├── graph/
│   └── workflow.py         # LangGraph orchestrator
│
├── agents/
│   ├── resume_reviewer.py
│   ├── ats_agent.py
│   ├── interview_agent.py
│   ├── answer_evaluator.py
│   └── career_advisor.py
│
├── models/
│   └── schemas.py          # Pydantic validation models
│
├── prompts/
│   ├── resume_reviewer.txt
│   ├── ats_agent.txt
│   ├── interview_agent.txt
│   ├── evaluator.txt
│   └── career_advisor.txt
│
├── utils/
│   ├── parser.py           # PDF/DOCX extraction
│   ├── logger.py           # Structured logging
│   └── __init__.py
│
├── requirements.txt
├── .env.example
└── README.md
```

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- Google Gemini API key (get free at [Google AI Studio](https://aistudio.google.com))

### Installation

1. **Clone the repository**
```bash
cd smart-resume-coach
```

2. **Create virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure environment**
```bash
cp .env.example .env
# Edit .env with your Google Gemini API key
```

5. **Run application**
```bash
streamlit run app.py
```

The UI will open at `http://localhost:8501`

## 📊 Shared State Schema

All agents operate on a shared `InterviewState`:

```python
class InterviewState(TypedDict):
    resume_text: str                           # Parsed resume
    job_description: str                       # Target job description
    resume_feedback: dict                      # Resume Reviewer output
    ats_analysis: dict                         # ATS Agent output
    interview_questions: dict                  # Interview Generator output
    interview_answers: dict                    # User-provided answers
    answer_evaluations: list                   # Evaluator output
    career_strategy: dict                      # Career Advisor output
```

## 🧪 Output Validation

Every agent returns validated JSON using Pydantic:
- ✅ **Schema validation** - Type checking via Pydantic models
- ♻️ **Automatic retry** - One retry on JSON parse failure
- 📋 **Structured output** - Deterministic field names and formats

This ensures:
- Production-grade stability
- Predictable downstream processing
- Easy integration with other systems

## 🎯 User Flow

1. **Upload Resume** (PDF or DOCX)
2. **Paste Job Description** (text)
3. **Initial Analysis** → System generates 12-15 interview questions
4. **Answer Questions** → 3 rounds of interview questions
5. **Receive Career Strategy** → Detailed roadmap with 30/90/180-day milestones

## 📊 Metrics Tracked

| Metric | Range | Meaning |
|--------|-------|---------|
| **ATS Score** | 0-100 | Resume parsing compatibility |
| **Resume Clarity** | 0-100 | Ease of understanding achievements |
| **Resume Impact** | 0-100 | Strength of quantified achievements |
| **Interview Depth** | 0-100 | Sophistication of answer reasoning |
| **Interview Clarity** | 0-100 | Communication quality |
| **Career Readiness** | 0-100 | Overall role-readiness assessment |

## 🚫 Explicit Non-Goals

This system **intentionally does NOT include:**
- ❌ RAG (Retrieval-Augmented Generation)
- ❌ Vector databases
- ❌ Chat interface
- ❌ Agent debates/discussions
- ❌ Autonomous loops
- ❌ Real-time streaming

This keeps the system:
✔ Explainable (clear signal sources)
✔ Finishable (bounded execution)
✔ Interview-safe (deterministic, reproducible)

## 🔧 Configuration

### Environment Variables

Create `.env` file:
```
GOOGLE_API_KEY=your_gemini_api_key_here
LOG_LEVEL=INFO
```

### LLM Configuration

Model: **Gemini 1.5 Flash** (default)
- Temperature: 0.3-0.5 (precise, consistent)
- Max tokens: 1500-2500 (sufficient output length)

To use different model, modify agent files:
```python
llm = ChatGoogleGenerativeAI(
    model="gemini-1.5-pro",  # Change here
    temperature=0.3,
    max_tokens=2000
)
```

## 📚 Data Flow Example

```
User Input:
├── Resume (PDF) → Extracted text
├── Job Description (Text) → Cleaned text
└── Interview Answers → Structured dict

Agent 1: Resume Reviewer
└── Output: ResumeFeedback(strengths=[], weaknesses=[], clarity_score=85, ...)

Agent 2: ATS Optimizer
└── Output: ATSAnalysis(ats_score=78, keyword_coverage={...}, ...)

Agent 3: Interview Generator
└── Output: InterviewQuestions(round_1=[...], round_2=[...], round_3=[...])

Agent 4: Answer Evaluator
└── Output: [AnswerEvaluation(...), AnswerEvaluation(...), ...]

Agent 5: Career Advisor
└── Output: CareerStrategy(readiness_score=82, next_roles=[...], roadmap=[...])

Final State → Streamlit UI
```

## 🔄 Orchestration Details

The LangGraph workflow ensures:

1. **Sequential execution** - No parallelism, clear dependency order
2. **State persistence** - All agent outputs accumulated in shared state
3. **Error handling** - Graceful degradation with logging
4. **Determinism** - Same input always produces same output structure

Key nodes:
```
START → resume_reviewer → ats_optimizer → interview_generator 
      → answer_evaluator → career_advisor → END
```

## 🎓 Example Outputs

### Resume Signal
```json
{
  "hire_signal": "Conditional",
  "clarity_score": 78,
  "impact_score": 82,
  "strengths": ["Quantified achievements", "Clear career progression"],
  "weaknesses": ["Vague cloud experience", "Limited leadership examples"]
}
```

### ATS Score
```json
{
  "ats_score": 82,
  "missing_keywords": ["Kubernetes", "Apache Spark"],
  "formatting_risks": ["Use standard date format (MM/YYYY)"]
}
```

### Career Strategy
```json
{
  "career_verdict": "Hire with 2-week onboarding for cloud-specific training",
  "readiness_score": 78,
  "next_roles": ["Staff Engineer", "Engineering Manager", "Tech Lead"],
  "day_30_milestones": [
    "Complete AWS Solutions Architect certification",
    "Deploy one production system on AWS"
  ]
}
```

## 🐛 Troubleshooting

### API Key Issues
```
Error: "API key not valid. Please pass a valid API key."
→ Check GOOGLE_API_KEY in .env
→ Verify key has Gemini API access
```

### Resume Parsing Errors
```
Error: "Error reading PDF: ..."
→ Ensure PDF is text-extractable (not scanned image)
→ Try DOCX format alternatively
```

### JSON Parsing Errors
```
Error: "Could not parse JSON from response"
→ LLM response was malformed
→ Automatic retry triggered
→ If persistent, check model output length
```

### Memory Issues
```
Streamlit state management → Session state persists across runs
→ Clear browser cache or use --logger.level=debug for detailed logs
```

## 📈 Performance

Typical execution time: **3-5 minutes** depending on:
- Resume length (longer = more processing)
- Job description complexity
- Number of interview answers provided
- API latency

Bottlenecks:
1. Resume parsing (PDF → text)
2. LLM inference (multiple calls)
3. JSON validation

## 🔐 Security & Privacy

- ✅ **No data storage** - Everything runs in memory
- ✅ **No logging of sensitive data** - Only errors logged
- ✅ **Local processing** - Streamlit runs locally
- ✅ **API calls only** - LLM calls to Google Gemini only

## 📝 License

MIT License - See LICENSE file

## 🤝 Contributing

Contributions welcome! Areas for improvement:
- Support for additional LLM providers (OpenAI, Claude, etc.)
- Additional resume formats (plain text, LinkedIn)
- More sophisticated ATS simulation (company-specific rules)
- Interview difficulty calibration
- A/B testing framework for prompt optimization

## 📧 Support

For issues or questions:
1. Check troubleshooting section above
2. Review logs in `logs/` directory
3. Open an issue with full error details

---

**Built with:** LangChain, LangGraph, Streamlit, Pydantic, Google Gemini
#   S m a r t R e s u m e 
 
 
