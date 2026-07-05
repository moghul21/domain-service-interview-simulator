from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any
from datetime import datetime

# Start Session Request
class SessionStartRequest(BaseModel):
    domain: str = Field(default="hospitality", description="The interview domain (e.g. hospitality).")
    job_description: Optional[str] = Field(default=None, description="Optional job description for dynamic RAG question generation.")
    use_dynamic_questions: bool = Field(default=False, description="Whether to use RAG dynamic question generation.")
    num_questions: int = Field(default=5, ge=1, le=10, description="Number of questions to ask (between 1 and 10).")

# Start Session Response
class SessionStartResponse(BaseModel):
    session_id: str
    questions: List[Dict[str, Any]] = Field(description="List of questions in this session.")

# Get Question Response
class QuestionResponse(BaseModel):
    id: str
    category: str
    question: str
    suggested_duration: int
    index: int
    total: int

# Submit Answer Request
class AnswerSubmitRequest(BaseModel):
    question_index: int = Field(description="The index of the question being answered (0-indexed).")
    answer_text: str = Field(description="Candidate's raw text answer.")
    timer_expired: bool = Field(default=False, description="Whether the answer was auto-submitted due to timer expiration.")

# Submit Answer Response
class AnswerSubmitResponse(BaseModel):
    overall_score: float
    feedback: str
    criteria_scores: Dict[str, float]

# Single Answer Report detail
class AnswerReportItem(BaseModel):
    question_text: str
    answer_text: str
    score_clarity: float
    score_relevance: float
    score_structure: float
    score_domain_knowledge: float
    overall_score: float
    feedback: str
    timer_expired: bool

# Final Report Response
class SessionReportResponse(BaseModel):
    session_id: str
    domain: str
    job_description: Optional[str]
    overall_score: Optional[float]
    started_at: datetime
    answers: List[AnswerReportItem]
    summary: str
    strengths: List[str]
    weaknesses: List[str]

# History Item
class HistorySessionItem(BaseModel):
    id: str
    started_at: datetime
    domain: str
    job_description: Optional[str]
    overall_score: Optional[float]
    question_count: int
