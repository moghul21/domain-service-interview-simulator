# Use a slim, stable Python base image
FROM python:3.10-slim

# Set environment configurations
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DATABASE_URL=sqlite:///db/interview.db
ENV CHROMA_DB_DIR=chroma_db
ENV API_BASE_URL=http://localhost:8000

# Set working directory
WORKDIR /app

# Install system dependencies (needed for compiling certain modules if any)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy and install python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application files
COPY data/ ./data/
COPY db/ ./db/
COPY rag/ ./rag/
COPY backend/ ./backend/
COPY frontend/ ./frontend/
COPY scripts/ ./scripts/
COPY tests/ ./tests/
COPY README.md .
COPY .env.example .

# Expose ports: 8000 (FastAPI), 8501 (Streamlit)
EXPOSE 8000
EXPOSE 8501

# Run the seeding and start services using the unified run script
CMD ["python", "scripts/run_app.py"]
