import os
import json
from typing import List, Dict, Any
from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import Chroma

# Load env variables
load_dotenv()

CHROMA_DB_DIR = os.getenv("CHROMA_DB_DIR", "chroma_db")
COLLECTION_NAME = "hospitality_questions"

def get_embeddings_model():
    """
    Returns GoogleGenerativeAIEmbeddings or OpenAIEmbeddings if an API key is present,
    otherwise returns a mock embedding class for test environment robustness.
    """
    gemini_key = os.getenv("GEMINI_API_KEY")
    if gemini_key and gemini_key != "your-gemini-api-key-here" and len(gemini_key.strip()) > 0:
        return GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001", google_api_key=gemini_key)
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key and api_key != "your-openai-api-key-here" and len(api_key.strip()) > 0:
        return OpenAIEmbeddings(openai_api_key=api_key)
    else:
        # Mock embeddings for offline/testing/seeding without key
        class MockEmbeddings:
            def embed_documents(self, texts: List[str]) -> List[List[float]]:
                # Returns dummy 1536-dim vector for each text
                return [[0.1] * 1536 for _ in texts]
            def embed_query(self, text: str) -> List[float]:
                return [0.1] * 1536
        return MockEmbeddings()

def initialize_vector_store() -> Chroma:
    """
    Initializes the local Chroma database.
    """
    embeddings = get_embeddings_model()
    # Initialize Chroma client with persistent directory
    db = Chroma(
        persist_directory=CHROMA_DB_DIR,
        embedding_function=embeddings,
        collection_name=COLLECTION_NAME
    )
    return db

def ingest_questions(json_file_path: str):
    """
    Loads questions from a JSON file and ingests them into the Chroma vector store.
    """
    if not os.path.exists(json_file_path):
        raise FileNotFoundError(f"Questions file not found at {json_file_path}")
        
    with open(json_file_path, "r", encoding="utf-8") as f:
        questions_data = json.load(f)
        
    documents = []
    for item in questions_data:
        # Create a document for each question.
        # We index the question text.
        text_content = f"Category: {item['category']}\nQuestion: {item['question']}"
        metadata = {
            "id": item["id"],
            "category": item["category"],
            "question": item["question"],
            "ideal_points": json.dumps(item["ideal_points"]),
            "suggested_duration": item["suggested_duration"]
        }
        documents.append(Document(page_content=text_content, metadata=metadata))
        
    db = initialize_vector_store()
    
    # Simple check and cleanup to prevent duplicates on multiple runs
    try:
        existing = db.get()
        if existing and len(existing["ids"]) > 0:
            # Delete old documents to start fresh on re-seed
            db.delete(ids=existing["ids"])
    except Exception:
        pass
        
    db.add_documents(documents)
    print(f"Successfully ingested {len(documents)} questions into ChromaDB (collection: {COLLECTION_NAME}).")

def retrieve_similar_questions(query: str, k: int = 5) -> List[Dict[str, Any]]:
    """
    Retrieves the top k most similar questions from the vector store based on the query.
    """
    db = initialize_vector_store()
    # Simple search
    results = db.similarity_search(query, k=k)
    
    retrieved = []
    for doc in results:
        meta = doc.metadata
        retrieved.append({
            "id": meta.get("id"),
            "category": meta.get("category"),
            "question": meta.get("question"),
            "ideal_points": json.loads(meta.get("ideal_points", "[]")),
            "suggested_duration": int(meta.get("suggested_duration", 90))
        })
    return retrieved
