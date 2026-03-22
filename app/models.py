from pydantic import BaseModel
from typing import List, Optional


class CompanyRequest(BaseModel):
    company_name: str
    product_name: Optional[str] = None


class CompanyBriefing(BaseModel):
    company_name: str
    company_overview: str
    product_overview: Optional[str] = None
    recent_moves: List[str]
    strengths: List[str]
    red_flags: List[str]
    competitive_landscape: str
    pm_insights: List[str]
    ai_insights: List[str]
    financial_insights: List[str]
    interview_angles: List[str]
    questions_to_ask: List[str]
    sources: List[str]
