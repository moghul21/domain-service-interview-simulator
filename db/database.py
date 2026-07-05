import os
from datetime import datetime
import uuid
from sqlalchemy import create_engine, Column, String, Float, Integer, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from dotenv import load_dotenv

# Load env vars
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///db/interview.db")

# Create parent folder if database is sqlite and path contains subfolders
if DATABASE_URL.startswith("sqlite:///"):
    db_path = DATABASE_URL.replace("sqlite:///", "")
    db_dir = os.path.dirname(db_path)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir, exist_ok=True)

engine = create_engine(
    DATABASE_URL, 
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class SessionModel(Base):
    __tablename__ = "sessions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    started_at = Column(DateTime, default=datetime.utcnow)
    domain = Column(String(50), nullable=False)
    job_description = Column(Text, nullable=True)
    overall_score = Column(Float, nullable=True)
    summary_report = Column(Text, nullable=True) # Will store JSON string or text summary
    questions_json = Column(Text, nullable=True) # Will store JSON string of active questions list

    # Relationship to answers
    answers = relationship("AnswerModel", back_populates="session", cascade="all, delete-orphan")

class AnswerModel(Base):
    __tablename__ = "answers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(36), ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False)
    question_text = Column(Text, nullable=False)
    answer_text = Column(Text, nullable=False)
    
    # Criteria scores
    score_clarity = Column(Float, nullable=False)
    score_relevance = Column(Float, nullable=False)
    score_structure = Column(Float, nullable=False)
    score_domain_knowledge = Column(Float, nullable=False)
    
    overall_score = Column(Float, nullable=False)
    feedback = Column(Text, nullable=False)
    timer_expired = Column(Boolean, default=False)
    submitted_at = Column(DateTime, default=datetime.utcnow)

    session = relationship("SessionModel", back_populates="answers")

def init_db():
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
