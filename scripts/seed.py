import os
import json
import uuid
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Ensure we can import from project root
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.database import init_db, SessionLocal, SessionModel, AnswerModel
from rag.vector_store import ingest_questions

def seed_sqlite():
    print("Seeding SQLite database...")
    init_db()
    db = SessionLocal()
    
    # Check if we already have seeded data to avoid duplicate bloat
    if db.query(SessionModel).count() > 0:
        print("SQLite database already has sessions. Skipping SQLite seeding.")
        db.close()
        return

    # Add 2 historical sessions
    # Session 1: 2 days ago
    sess_id_1 = str(uuid.uuid4())
    session_1 = SessionModel(
        id=sess_id_1,
        started_at=datetime.utcnow() - timedelta(days=2),
        domain="hospitality",
        job_description="Junior Front Desk Agent",
        overall_score=3.5,
        summary_report=json.dumps({
            "session_id": sess_id_1,
            "overall_score": 3.5,
            "summary": "The candidate shows good basic customer service skills but needs to structure behavioral answers using the STAR method and expand on domain-specific policies.",
            "strengths": ["Clear spoken clarity", "Polite and customer-first attitude"],
            "weaknesses": ["Lack of STAR structure in answers", "Did not mention specific security check-in procedures"]
        })
    )
    
    # Answers for Session 1
    ans_1_1 = AnswerModel(
        session_id=sess_id_1,
        question_text="Describe a time when you had to deal with an extremely upset or irate guest. How did you resolve the situation and turn their experience around?",
        answer_text="I had a guest who was upset because his room wasn't ready. I just told him sorry and gave him a free drink at the bar. He waited there until it was ready. He was okay after that.",
        score_clarity=3.5,
        score_relevance=4.0,
        score_structure=2.5,
        score_domain_knowledge=3.0,
        overall_score=3.25,
        feedback="The response is relevant but lacks a structured explanation of the Situation, Action, and Result (STAR). Expand on how you calmed the guest down and handled their frustration.",
        timer_expired=False,
        submitted_at=datetime.utcnow() - timedelta(days=2, hours=1)
    )
    
    ans_1_2 = AnswerModel(
        session_id=sess_id_1,
        question_text="A guest complaints that housekeeping did not clean their room properly. How do you handle this complaint?",
        answer_text="I apologize to them and call housekeeping to clean it immediately. I make sure it gets done fast so they are happy.",
        score_clarity=4.0,
        score_relevance=4.5,
        score_structure=3.0,
        score_domain_knowledge=3.5,
        overall_score=3.75,
        feedback="A solid, direct action. To improve, mention follow-up steps (e.g. checking in with the guest afterward) or offering a small service recovery token.",
        timer_expired=False,
        submitted_at=datetime.utcnow() - timedelta(days=2, hours=1, minutes=10)
    )
    
    # Session 2: 1 day ago
    sess_id_2 = str(uuid.uuid4())
    session_2 = SessionModel(
        id=sess_id_2,
        started_at=datetime.utcnow() - timedelta(days=1),
        domain="hospitality",
        job_description="Front Desk Supervisor",
        overall_score=4.4,
        summary_report=json.dumps({
            "session_id": sess_id_2,
            "overall_score": 4.4,
            "summary": "Excellent performance showing advanced service recovery knowledge, professional terminology, and well-structured answers.",
            "strengths": ["Structured STAR responses", "Deep domain knowledge", "Effective guest recovery techniques"],
            "weaknesses": ["Could slightly refine answer clarity by being more concise"]
        })
    )
    
    # Answers for Session 2
    ans_2_1 = AnswerModel(
        session_id=sess_id_2,
        question_text="If the hotel is overbooked and a guest with a guaranteed reservation arrives, what steps do you take to 'walk' the guest?",
        answer_text="First, I would apologize sincerely for the inconvenience, maintaining a calm and professional demeanor. I would explain that we are fully committed but have pre-arranged comparable accommodations at our sister hotel nearby. I would cover their transportation costs, pay for their first night's stay at the new property, and offer a voucher for a complimentary dinner in our restaurant upon their return. I would also personally follow up with the sister property's supervisor to ensure a smooth check-in.",
        score_clarity=4.5,
        score_relevance=5.0,
        score_structure=4.5,
        score_domain_knowledge=4.5,
        overall_score=4.6,
        feedback="Outstanding answer. You covered all core industry standard protocols for walking a guest, including transportation, financial coverage, and relationship recovery. Very professional.",
        timer_expired=False,
        submitted_at=datetime.utcnow() - timedelta(days=1, hours=1)
    )
    
    ans_2_2 = AnswerModel(
        session_id=sess_id_2,
        question_text="What is your procedure for verifying guest identities and payment methods during check-in, and why is this important?",
        answer_text="When checking in a guest, I ask for their government-issued photo ID and the credit card used for the reservation. I verify that the name matches the booking. This is crucial to prevent card fraud, verify age requirements, and ensure guest safety and privacy by not releasing keys to unauthorized individuals.",
        score_clarity=4.5,
        score_relevance=4.0,
        score_structure=4.0,
        score_domain_knowledge=4.5,
        overall_score=4.2,
        feedback="Excellent emphasis on security and fraud prevention protocols. You accurately identified why identity checks are standard operational procedures.",
        timer_expired=False,
        submitted_at=datetime.utcnow() - timedelta(days=1, hours=1, minutes=10)
    )
    
    db.add(session_1)
    db.add(ans_1_1)
    db.add(ans_1_2)
    db.add(session_2)
    db.add(ans_2_1)
    db.add(ans_2_2)
    
    db.commit()
    db.close()
    print("Successfully seeded SQLite database with history.")

def main():
    print("Starting database seeding process...")
    # Seed SQLite
    seed_sqlite()
    
    # Ingest standard questions into ChromaDB
    questions_json_path = os.path.join("data", "questions.json")
    if os.path.exists(questions_json_path):
        print(f"Found questions file at {questions_json_path}. Commencing Chroma ingestion...")
        ingest_questions(questions_json_path)
    else:
        print(f"ERROR: Questions file not found at {questions_json_path}. Cannot ingest into Chroma.")

if __name__ == "__main__":
    main()
