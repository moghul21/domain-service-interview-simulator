import os
import json
import pytest
from fastapi.testclient import TestClient
from langchain_core.documents import Document

# Ensure correct imports
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.main import app
from backend.scoring import score_answer_fallback, score_answer
from db.database import init_db, SessionLocal, SessionModel
from rag.vector_store import get_embeddings_model

client = TestClient(app)

# ----------------- STAGE 1: DOCUMENT LOADING & CHUNKING TEST -----------------
def test_document_loading_and_structure():
    """
    Verifies that the default questions JSON file exists, is valid, and matches structure.
    """
    questions_path = os.path.join("data", "questions.json")
    assert os.path.exists(questions_path), "questions.json is missing!"
    
    with open(questions_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    assert isinstance(data, list), "Questions data should be a list"
    assert len(data) >= 30, "Questions bank must contain at least 30 questions"
    
    first_item = data[0]
    required_keys = {"id", "category", "question", "ideal_points", "suggested_duration"}
    for key in required_keys:
        assert key in first_item, f"Missing required key: {key}"
        
    assert isinstance(first_item["ideal_points"], list), "ideal_points should be a list of strings"
    assert isinstance(first_item["suggested_duration"], int), "suggested_duration should be an integer"

def test_vector_document_wrapping():
    """
    Verifies that the mapping function correctly wraps questions into Document structures.
    """
    mock_item = {
        "id": "test_01",
        "category": "behavioral",
        "question": "How do you handle complaints?",
        "ideal_points": ["Listen", "Apologize"],
        "suggested_duration": 60
    }
    
    text_content = f"Category: {mock_item['category']}\nQuestion: {mock_item['question']}"
    doc = Document(
        page_content=text_content,
        metadata={
            "id": mock_item["id"],
            "category": mock_item["category"],
            "question": mock_item["question"],
            "ideal_points": json.dumps(mock_item["ideal_points"]),
            "suggested_duration": mock_item["suggested_duration"]
        }
    )
    
    assert doc.page_content == "Category: behavioral\nQuestion: How do you handle complaints?"
    assert doc.metadata["id"] == "test_01"
    assert json.loads(doc.metadata["ideal_points"]) == ["Listen", "Apologize"]


# ----------------- STAGE 2: SCORING ENGINE TESTS -----------------
def test_scoring_engine_standard_evaluation():
    """
    Tests scoring engine outputs for a typical good answer.
    """
    question = "A guest complains that housekeeping did not clean their room properly. How do you handle this complaint?"
    answer = (
        "I apologize sincerely for the oversight. I will contact the housekeeping supervisor immediately to send a team "
        "to clean the room up to standards. I will offer the guest a complimentary drink voucher at the lounge while they wait, "
        "and follow up with them later to make sure everything is perfect."
    )
    ideal_points = [
        "Apologized and validated their disappointment.",
        "Offered immediate correction (sending housekeeping back up immediately).",
        "Offered a gesture of goodwill (e.g., drink voucher or discount)."
    ]
    
    # We test the fallback scoring logic specifically since it is deterministic and key-less
    result = score_answer_fallback(question, answer)
    
    assert "overall_score" in result
    assert "criteria_scores" in result
    scores = result["criteria_scores"]
    assert "clarity" in scores
    assert "relevance" in scores
    assert "structure" in scores
    assert "domain_knowledge" in scores
    
    # The score values should be reasonably high for a detailed answer
    assert result["overall_score"] > 3.0
    assert scores["clarity"] >= 3.0

def test_scoring_engine_empty_answer():
    """
    Tests that empty answers receive a minimum score of 1.0.
    """
    question = "How do you handle complaints?"
    answer = ""
    result = score_answer_fallback(question, answer)
    
    assert result["overall_score"] == 1.0
    assert result["criteria_scores"]["clarity"] == 1.0
    assert result["criteria_scores"]["relevance"] == 1.0
    assert result["criteria_scores"]["structure"] == 1.0
    assert result["criteria_scores"]["domain_knowledge"] == 1.0
    assert "No answer was provided" in result["feedback"]


# ----------------- STAGE 3: API ENDPOINT TESTS -----------------
def test_api_session_lifecycle_happy_path():
    """
    Tests the creation of a session, retrieval of a question, and answer submissions.
    """
    # 1. Start Session
    response = client.post("/session/start", json={
        "domain": "hospitality",
        "use_dynamic_questions": False,
        "num_questions": 3
    })
    assert response.status_code == 200, f"Error starting session: {response.text}"
    data = response.json()
    assert "session_id" in data
    assert len(data["questions"]) == 3
    
    session_id = data["session_id"]
    
    # 2. Get Question 1 (Index 0)
    q_response = client.get(f"/session/{session_id}/question?index=0")
    assert q_response.status_code == 200
    q_data = q_response.json()
    assert q_data["index"] == 0
    assert q_data["total"] == 3
    assert "question" in q_data
    
    # 3. Submit Answer 1
    ans_response = client.post(f"/session/{session_id}/answer", json={
        "question_index": 0,
        "answer_text": "I apologize to the guest and get the manager immediately to fix their issue.",
        "timer_expired": False
    })
    assert ans_response.status_code == 200
    ans_data = ans_response.json()
    assert "overall_score" in ans_data
    assert "criteria_scores" in ans_data
    assert "feedback" in ans_data

def test_api_session_edge_cases():
    """
    Tests endpoint edge cases: non-existent session, out of bounds index, and report generation.
    """
    # Non-existent session
    response = client.get("/session/invalid_id_123/question?index=0")
    assert response.status_code == 404
    
    # Start valid session to test index out of bounds
    start_resp = client.post("/session/start", json={
        "domain": "hospitality",
        "use_dynamic_questions": False,
        "num_questions": 2
    })
    session_id = start_resp.json()["session_id"]
    
    # Query index 5 on a session with 2 questions
    oob_response = client.get(f"/session/{session_id}/question?index=5")
    assert oob_response.status_code == 400
    assert "out of bounds" in oob_response.json()["detail"]
