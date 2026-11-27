import os
import json
import random
from typing import List, Dict, Any
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field

# Load env variables
load_dotenv()

class DynamicQuestion(BaseModel):
    category: str = Field(description="The question category, e.g. behavioral, operations, customer-service.")
    question: str = Field(description="The actual interview question text.")
    ideal_points: List[str] = Field(description="List of 3-4 bullet points indicating what a perfect answer should contain.")
    suggested_duration: int = Field(description="Suggested duration in seconds (usually 60, 90, or 120).")

class DynamicQuestionsList(BaseModel):
    questions: List[DynamicQuestion] = Field(description="List of generated questions.")

def get_llm():
    """
    Retrieves the ChatGoogleGenerativeAI or ChatOpenAI client if an API key is set, else returns None.
    """
    gemini_key = os.getenv("GEMINI_API_KEY")
    if gemini_key and gemini_key != "your-gemini-api-key-here" and len(gemini_key.strip()) > 0:
        return ChatGoogleGenerativeAI(model="gemini-3.8-flash", temperature=0.7, google_api_key=gemini_key)
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key and api_key != "your-openai-api-key-here" and len(api_key.strip()) > 0:
        return ChatOpenAI(model="gpt-4o-mini", temperature=0.7, openai_api_key=api_key)
    return None

def generate_dynamic_questions(job_description: str, num_questions: int = 5) -> List[Dict[str, Any]]:
    """
    Retrieves reference questions from ChromaDB using job description as query,
    then uses LangChain to generate customized questions matching the job description.
    """
    from rag.vector_store import retrieve_similar_questions
    
    # 1. Retrieve similar questions as inspiration / structural context
    # Retrieve more than requested so the LLM has a diverse set of references
    reference_qs = retrieve_similar_questions(job_description, k=max(num_questions * 2, 7))
    
    llm = get_llm()
    if not llm:
        print("OPENAI_API_KEY not active. Falling back to returning retrieved reference questions.")
        # Fail-safe: Shuffle and return a subset of retrieved standard questions
        sampled = random.sample(reference_qs, min(num_questions, len(reference_qs)))
        # Format the IDs so we know they are fallback
        for idx, item in enumerate(sampled):
            item["id"] = f"fallback_{idx + 1}"
        return sampled

    # 2. Build the LangChain prompt template
    parser = JsonOutputParser(pydantic_object=DynamicQuestionsList)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", (
            "You are an expert HR Interviewer specializing in domain services (hospitality, public service, healthcare administration).\n"
            "Your task is to generate custom interview questions for a candidate based on a Job Description.\n"
            "You MUST use the provided Reference Questions as inspiration for the structure, style, and tone.\n\n"
            "Format the output strictly as a JSON object matching the schema below:\n{format_instructions}"
        )),
        ("user", (
            "Job Description:\n{job_description}\n\n"
            "Desired Number of Questions: {num_questions}\n\n"
            "Reference Questions for Inspiration:\n{reference_questions_str}\n\n"
            "Generate {num_questions} unique, challenging, and relevant interview questions targeting the specific requirements of the Job Description."
        ))
    ])
    
    # Format reference questions into string for the prompt
    ref_str = ""
    for idx, item in enumerate(reference_qs):
        ref_str += f"[{idx+1}] Category: {item['category']}\n"
        ref_str += f"Question: {item['question']}\n"
        ref_str += f"Ideal Points: {', '.join(item['ideal_points'])}\n\n"
        
    chain = prompt | llm | parser
    
    try:
        response = chain.invoke({
            "job_description": job_description,
            "num_questions": num_questions,
            "reference_questions_str": ref_str,
            "format_instructions": parser.get_format_instructions()
        })
        
        generated_list = []
        # Parse Pydantic output back to dictionaries
        for idx, q in enumerate(response.get("questions", [])):
            generated_list.append({
                "id": f"dyn_{idx + 1}",
                "category": q.get("category", "behavioral"),
                "question": q.get("question"),
                "ideal_points": q.get("ideal_points", []),
                "suggested_duration": q.get("suggested_duration", 90)
            })
            
        if len(generated_list) > 0:
            return generated_list
            
    except Exception as e:
        print(f"Error generating dynamic questions with LangChain: {e}. Falling back to standard reference questions.")
        
    # Return fallback if call fails
    sampled = random.sample(reference_qs, min(num_questions, len(reference_qs)))
    for idx, item in enumerate(sampled):
        item["id"] = f"fallback_{idx + 1}"
    return sampled
