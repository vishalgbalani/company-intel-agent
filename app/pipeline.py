import os
from typing import Optional, AsyncGenerator
from agents import Agent, Runner, function_tool
from tavily import TavilyClient
from app.models import CompanyBriefing


def _get_tavily_client() -> TavilyClient:
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        raise ValueError("TAVILY_API_KEY environment variable is not set")
    return TavilyClient(api_key=api_key)


@function_tool
def search_web(query: str) -> str:
    """Search the web for recent information. Returns titles, URLs, and content snippets."""
    client = _get_tavily_client()
    results = client.search(query=query, max_results=5)
    output = []
    for r in results.get("results", []):
        output.append(f"Title: {r['title']}\nURL: {r['url']}\nContent: {r['content']}")
    return "\n\n---\n\n".join(output) if output else "No results found."


def create_researcher_agent(company_name: str) -> Agent:
    return Agent(
        name="Company Researcher",
        model="gpt-4o-mini",
        instructions=f"""You are a thorough company research specialist. Your job is to gather comprehensive intelligence on {company_name}.

You MUST run ALL of the following searches using the search_web tool — do not skip any:

1. "{company_name} strategy 2026"
2. "{company_name} product launches 2025 2026"
3. "{company_name} competitors"
4. "{company_name} release notes"
5. "{company_name} engineering culture"
6. "{company_name} recent AI investments"
7. "{company_name} AI capabilities"
8. "{company_name} last annual report"
9. "{company_name} last quarterly earnings report"
10. "{company_name} recent layoffs OR hiring"

After completing ALL searches, compile a comprehensive research report that includes:
- Key findings from each search
- All source URLs encountered
- Any notable quotes, data points, or facts
- Dates for all recent events

Be thorough and specific. Include as many concrete details as possible.""",
        tools=[search_web],
    )


def create_analyst_agent(product_name: Optional[str]) -> Agent:
    product_context = f" with a focus on {product_name}" if product_name else ""
    return Agent(
        name="Interview Analyst",
        model="gpt-4o-mini",
        instructions=f"""You are an expert PM interview coach and product strategy analyst.

Analyze the provided research findings and extract a structured analysis{product_context}. Cover:

1. Company strengths (3-5 specific, evidence-backed strengths)
2. Weaknesses and red flags (3-5 concerns backed by evidence)
3. Strategic priorities and direction
4. PM-relevant insights — what product challenges are they likely facing? What opportunities exist?{(' Focus especially on ' + product_name + ' and its competitive dynamics.') if product_name else ''}
5. AI strategy — recent investments, capabilities, competitive positioning
6. Financial health — key metrics from earnings/annual report, growth trajectory
7. Cultural signals — engineering culture, hiring patterns, leadership style
8. Interview angles{(' specifically around ' + product_name) if product_name else ''} — what will they care about?
9. Smart, informed questions to ask the interviewer

Be analytical, specific, and actionable. Back assertions with evidence from the research.""",
    )


def create_briefing_writer_agent(company_name: str, product_name: Optional[str]) -> Agent:
    product_context = f" focused on {product_name}" if product_name else ""
    return Agent(
        name="Briefing Writer",
        model="gpt-4o-mini",
        instructions=f"""You are a professional briefing writer creating a PM Market Intelligence Brief for {company_name}{product_context}.

Using the research and analysis provided, produce a complete, polished CompanyBriefing. Requirements:

- company_overview: 3 clear sentences on what the company does, its market position, and core business model
- product_overview: {f'3-5 sentences describing {product_name}, its market position, key features, and how it fits into the company strategy' if product_name else 'leave as null — no product specified'}
- recent_moves: 5-7 specific, dated strategic moves (product launches, acquisitions, partnerships, leadership changes)
- strengths: 3-5 concrete competitive advantages with evidence
- red_flags: 3-5 genuine concerns or challenges a PM should know about
- competitive_landscape: 2-3 paragraphs naming specific competitors and how {company_name} differentiates
- pm_insights: 7-10 PM-relevant observations about product challenges, opportunities, and priorities{(' Emphasize insights relevant to ' + product_name + '.') if product_name else ''}
- ai_insights: 5-10 specific AI investments, capabilities, and strategic bets
- financial_insights: 5-10 data points from recent earnings/annual report (revenue, growth, margins, guidance)
- interview_angles: 5-7 specific talking points{(' around ' + product_name) if product_name else ''} that will resonate with the hiring team
- questions_to_ask: 5-7 sharp, informed questions that show you've done your homework
- sources: all URLs referenced in the research

Every field must be filled with specific, high-quality content. No generic filler.""",
        output_type=CompanyBriefing,
    )


async def run_pipeline(
    company_name: str,
    product_name: Optional[str],
) -> AsyncGenerator[dict, None]:
    try:
        # Stage 1: Research
        yield {"stage": "researching", "message": f"Running 10 targeted searches on {company_name}..."}

        researcher = create_researcher_agent(company_name)
        research_result = await Runner.run(
            researcher,
            input=f"Research {company_name} comprehensively using all required searches.",
            max_turns=25,
        )
        research_text = research_result.final_output

        yield {"stage": "researching", "message": "Research complete. Processing findings..."}

        # Stage 2: Analysis
        yield {"stage": "analyzing", "message": "Extracting PM insights and competitive intelligence..."}

        analyst = create_analyst_agent(product_name)
        analysis_result = await Runner.run(
            analyst,
            input=f"Research findings for {company_name}:\n\n{research_text}",
            max_turns=5,
        )
        analysis_text = analysis_result.final_output

        yield {"stage": "analyzing", "message": "Analysis complete. Writing briefing..."}

        # Stage 3: Briefing
        yield {"stage": "writing", "message": "Structuring your personalized briefing..."}

        writer = create_briefing_writer_agent(company_name, product_name)
        briefing_result = await Runner.run(
            writer,
            input=f"Research:\n{research_text}\n\nAnalysis:\n{analysis_text}",
            max_turns=5,
        )
        briefing: CompanyBriefing = briefing_result.final_output

        yield {"stage": "complete", "briefing": briefing.model_dump()}

    except Exception as e:
        yield {"stage": "error", "message": str(e)}
