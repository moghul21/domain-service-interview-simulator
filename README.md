# Domain Service Interview Simulator

An AI-powered interview practice tool designed for hospitality, healthcare administration, and public-service support roles (Hospitality as default).

This application allows users to practice role-specific and behavioral interview questions under timed conditions. User answers are evaluated in real-time against a multi-criteria rubric (Clarity, Relevance, Structure, and Domain Knowledge) using LangChain and OpenAI, and saved into a history dashboard to track scoring trends.

---

## Features

- **Domain-Specific Question Bank**: Pre-loaded with ~30 high-quality hospitality questions.
- **RAG-based Dynamic Question Generation**: Generates contextual questions tailored to a specific job description input using ChromaDB vector search.
- **Timed Interview Sessions**: Configurable countdown timers with automatic submission on expiration.
- **Rubric-Based Scoring Engine**: Evaluates answers with LangChain and OpenAI, providing detailed breakdown scores and helpful feedback.
- **Session Reports**: Review strengths, improvements, and download a report.
- **History Dashboard**: SQLite-backed history tracking with simple performance trend charts in Streamlit.

---

## Architecture Diagram

```text
       ┌────────────────────────┐
       │   Streamlit Frontend   │
       └───────────┬────────────┘
                   │ HTTP / REST
                   ▼
       ┌────────────────────────┐
       │     FastAPI Backend    │
       └─────┬────────────┬─────┘
             │            │
             ▼            ▼
     ┌──────────────┐   ┌──────────────────────────┐
     │  SQLite DB   │   │  LangChain Orchestrator  │
     │ (db/history) │   └─────┬──────────────┬─────┘
     └──────────────┘         │              │
                              ▼              ▼
                       ┌──────────────┐   ┌─────────────┐
                       │  Chroma DB   │   │ OpenAI API  │
                       │ (rag/vector) │   │ (LLM/Embed) │
                       └──────────────┘   └─────────────┘
```

---

## Setup Instructions

### Prerequisites
- Python 3.10+
- OpenAI API Key

### Installation

1. **Clone the Repository and Navigate to the Directory**:
   ```bash
   git clone https://github.com/YOUR_USERNAME/domain-service-interview-simulator.git
   cd domain-service-interview-simulator
   ```

2. **Create and Activate a Virtual Environment**:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Environment Configuration**:
   Copy `.env.example` to `.env` and fill in your details:
   ```bash
   copy .env.example .env
   ```
   Add your actual `OPENAI_API_KEY` to the `.env` file.

5. **Seed the Databases**:
   Populate SQLite and ingest sample questions into the vector store:
   ```bash
   python -m scripts.seed
   ```

---

## Running the Application

### 1. Run the FastAPI Backend
```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```
The API documentation will be available at `http://127.0.0.1:8000/docs`.

### 2. Run the Streamlit Frontend
In a new terminal window (with the virtual environment activated):
```bash
streamlit run frontend/app.py
```
Open `http://localhost:8501` in your browser.

---

## Verification and Testing

To run the unit tests:
```bash
pytest tests/
```
