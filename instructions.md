# PM Market Intelligence Agent — Architecture Spec

Build a complete production-ready PM Market Intelligence Agent that generates company research, competitive analysis and interview prep , built for Product Managers. Given a company name and optionally a role title, it produces a structured briefing with company overview, recent strategic moves, competitive landscape, PM-relevant insights, and suggested interview questions.

## Architecture

Three-agent pipeline using the OpenAI Agents SDK:

1. **Company Researcher** — uses Tavily search to gather recent company news, strategy, financials, product launches, release notes, leadership changes, last annual report, last quarterly earnings report, recent AI investments, AI capabilities and competitor activity. Runs 3-5 targeted searches per company (e.g., "[company] strategy 2026", "[company] product launches", "[company] competitors", "[company] release notes", "[company] engineering culture", "[company] recent AI investments", "[company] AI capabilities", "[company] last annual report", "[company] last quarterly earnings report", "[company] recent layoffs OR hiring").

2. **Interview Analyst** — takes research findings and extracts: company strengths, weaknesses/red flags, strategic priorities, PM-relevant insights (what product challenges they're likely facing), and cultural signals. If a role title is provided, tailors analysis to that specific role.

3. **Briefing Writer** — produces a structured briefing using Pydantic output model.

## Pydantic Output Models
```python
class CompanyBriefing(BaseModel):
    company_name: str
    company_overview: str  # What the company does in 3 sentences
    recent_moves: List[str]  # 5-7 recent strategic moves or news items
    strengths: List[str]  # 3-5 company strengths
    red_flags: List[str]  # 3-5 concerns or challenges
    competitive_landscape: str  # 2-3 paragraph overview of competitors
    pm_insights: List[str]  # 7-10 PM-relevant observations (product challenges, opportunities, release notes)
    ai_insights: List[str]  # 5 - 10 AI Insights (recent AI investments, AI capabilities)
    financial_insights: List[str]  # 5 - 10 Financial Insights (last annual report, last quarterly earnings report)
    interview_angles: List[str]  # 5-7 talking points tailored to the role
    questions_to_ask: List[str]  # 5-7 smart questions to ask the interviewer
    sources: List[str]  # URLs of sources used
```

## Production Setup

1. `app/main.py` — FastAPI server with CORS, GET /health, POST /briefing endpoint with SSE streaming
2. `app/pipeline.py` — Three-agent pipeline using factory pattern for the Researcher. Async generator yielding stage events.
3. `app/models.py` — CompanyRequest (company_name: str, role_title: Optional[str]) and CompanyBriefing Pydantic models
4. `index.html` — Clean frontend with: company name input, optional role title input, "Generate Briefing" button, streaming progress indicators, and formatted briefing display with sections for each field. Make it visually professional.
5. `test_api.py` — Test script
6. `Procfile`, `railway.toml`, `requirements.txt`

## Key Details

- Use `from agents import Agent, Runner, function_tool` (NOT openai_agents)
- Use gpt-4o-mini as the model (cost efficiency)
- Tavily API key from environment (TAVILY_API_KEY)
- OpenAI API key from environment (OPENAI_API_KEY)
- Unique session ID per request via uuid
- SSE streams real-time status updates
- The Researcher MUST run multiple Tavily searches (not just one) to get comprehensive coverage
- The frontend should render each section of the briefing clearly with headers
- Include a subtle footer: "Powered by GPT-4o-mini · Tavily"

Deliver all files ready to run locally and deploy to Railway.