import os
import json
import random
from typing import List, Dict, Any
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from dotenv import load_dotenv

# Import models & modules
from db.database import get_db, SessionModel, AnswerModel, init_db
from backend.models import (
    SessionStartRequest,
    SessionStartResponse,
    QuestionResponse,
    AnswerSubmitRequest,
    AnswerSubmitResponse,
    SessionReportResponse,
    AnswerReportItem,
    HistorySessionItem
)
from backend.scoring import score_answer, generate_final_report
from rag.question_generator import generate_dynamic_questions

load_dotenv()

app = FastAPI(
    title="Domain Service Interview Simulator API",
    description="Backend API for timed interview practice with rubric-based scoring.",
    version="1.0.0"
)

# Enable CORS for external access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize tables upon startup
@app.on_event("startup")
def on_startup():
    init_db()

@app.post("/session/start", response_model=SessionStartResponse)
def start_session(request: SessionStartRequest, db: Session = Depends(get_db)):
    """
    Starts a new interview practice session.
    Fetches questions either dynamically (using RAG over job description)
    or randomly selects from the default question bank.
    """
    questions = []
    
    if request.use_dynamic_questions and request.job_description:
        # Dynamic RAG-based question generation
        questions = generate_dynamic_questions(
            job_description=request.job_description,
            num_questions=request.num_questions
        )
    else:
        # Load standard questions
        questions_path = os.path.join("data", "questions.json")
        if not os.path.exists(questions_path):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Default question bank not found on server."
            )
            
        with open(questions_path, "r", encoding="utf-8") as f:
            all_questions = json.load(f)
            
        # Filter by domain category if relevant or sample from all
        # (Hospitality is default, so we sample from all ~30 questions in data/questions.json)
        questions = random.sample(all_questions, min(request.num_questions, len(all_questions)))
        # Assign numeric string IDs
        for idx, item in enumerate(questions):
            item["id"] = f"std_{idx + 1}"

    # Save session in database
    db_session = SessionModel(
        domain=request.domain,
        job_description=request.job_description,
        questions_json=json.dumps(questions)
    )
    db.add(db_session)
    db.commit()
    db.refresh(db_session)
    
    return SessionStartResponse(
        session_id=db_session.id,
        questions=questions
    )

@app.get("/session/{session_id}/question", response_model=QuestionResponse)
def get_question(session_id: str, index: int, db: Session = Depends(get_db)):
    """
    Retrieves the question at the specified index for a given session.
    """
    db_session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    if not db_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found."
        )
        
    questions = json.loads(db_session.questions_json or "[]")
    if index < 0 or index >= len(questions):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Question index {index} is out of bounds. Session has {len(questions)} questions."
        )
        
    q = questions[index]
    return QuestionResponse(
        id=q["id"],
        category=q["category"],
        question=q["question"],
        suggested_duration=q.get("suggested_duration", 90),
        index=index,
        total=len(questions)
    )

@app.post("/session/{session_id}/answer", response_model=AnswerSubmitResponse)
def submit_answer(session_id: str, request: AnswerSubmitRequest, db: Session = Depends(get_db)):
    """
    Submits a candidate's answer to a question.
    Scores the answer using LLM/LangChain and logs details in database.
    """
    db_session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    if not db_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found."
        )
        
    questions = json.loads(db_session.questions_json or "[]")
    if request.question_index < 0 or request.question_index >= len(questions):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid question index."
        )
        
    q_data = questions[request.question_index]
    question_text = q_data["question"]
    ideal_points = q_data.get("ideal_points", [])
    
    # Run the scoring engine
    eval_result = score_answer(
        question_text=question_text,
        answer_text=request.answer_text,
        ideal_points=ideal_points
    )
    
    # Save the answer record in SQLite
    db_answer = AnswerModel(
        session_id=session_id,
        question_text=question_text,
        answer_text=request.answer_text,
        score_clarity=eval_result["criteria_scores"]["clarity"],
        score_relevance=eval_result["criteria_scores"]["relevance"],
        score_structure=eval_result["criteria_scores"]["structure"],
        score_domain_knowledge=eval_result["criteria_scores"]["domain_knowledge"],
        overall_score=eval_result["overall_score"],
        feedback=eval_result["feedback"],
        timer_expired=request.timer_expired
    )
    db.add(db_answer)
    db.commit()
    
    return AnswerSubmitResponse(
        overall_score=eval_result["overall_score"],
        feedback=eval_result["feedback"],
        criteria_scores=eval_result["criteria_scores"]
    )

@app.get("/session/{session_id}/report", response_model=SessionReportResponse)
def get_session_report(session_id: str, db: Session = Depends(get_db)):
    """
    Generates and returns the final interview performance summary report.
    Calculates overall averages and leverages LangChain to build strengths and improvement areas.
    """
    db_session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    if not db_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found."
        )
        
    db_answers = db_session.answers
    
    # If no questions have been answered yet, return empty summary structure
    if not db_answers:
        return SessionReportResponse(
            session_id=session_id,
            domain=db_session.domain,
            job_description=db_session.job_description,
            overall_score=0.0,
            started_at=db_session.started_at,
            answers=[],
            summary="No answers submitted in this session.",
            strengths=[],
            weaknesses=[]
        )
        
    # Format answers list for report generation
    answers_data = []
    total_score = 0.0
    for ans in db_answers:
        answers_data.append({
            "question_text": ans.question_text,
            "answer_text": ans.answer_text,
            "score_clarity": ans.score_clarity,
            "score_relevance": ans.score_relevance,
            "score_structure": ans.score_structure,
            "score_domain_knowledge": ans.score_domain_knowledge,
            "overall_score": ans.overall_score,
            "feedback": ans.feedback
        })
        total_score += ans.overall_score
        
    avg_score = round(total_score / len(db_answers), 2)
    
    # Generate final review using LangChain
    report_analysis = generate_final_report(answers_data)
    
    # Save the overall results in the session record
    db_session.overall_score = avg_score
    db_session.summary_report = json.dumps(report_analysis)
    db.commit()
    
    # Map model responses
    report_items = []
    for ans in db_answers:
        report_items.append(
            AnswerReportItem(
                question_text=ans.question_text,
                answer_text=ans.answer_text,
                score_clarity=ans.score_clarity,
                score_relevance=ans.score_relevance,
                score_structure=ans.score_structure,
                score_domain_knowledge=ans.score_domain_knowledge,
                overall_score=ans.overall_score,
                feedback=ans.feedback,
                timer_expired=ans.timer_expired
            )
        )
        
    return SessionReportResponse(
        session_id=session_id,
        domain=db_session.domain,
        job_description=db_session.job_description,
        overall_score=avg_score,
        started_at=db_session.started_at,
        answers=report_items,
        summary=report_analysis.get("summary", ""),
        strengths=report_analysis.get("strengths", []),
        weaknesses=report_analysis.get("weaknesses", [])
    )

@app.get("/history", response_model=List[HistorySessionItem])
def get_history(db: Session = Depends(get_db)):
    """
    Returns a list of all past completed interview sessions.
    """
    # Fetch only sessions that have overall scores calculated (meaning they completed)
    sessions = db.query(SessionModel).order_by(SessionModel.started_at.desc()).all()
    
    history_items = []
    for s in sessions:
        questions = json.loads(s.questions_json or "[]")
        history_items.append(
            HistorySessionItem(
                id=s.id,
                started_at=s.started_at,
                domain=s.domain,
                job_description=s.job_description,
                overall_score=s.overall_score,
                question_count=len(questions)
            )
        )
    return history_items
