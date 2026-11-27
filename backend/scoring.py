import os
import json
from typing import Dict, Any, List
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

# Load env variables
load_dotenv()

# Define the Pydantic models for structured output parsing
class RubricScoreBreakdown(BaseModel):
    clarity: float = Field(description="Score for clarity (1.0 to 5.0) based on articulateness, professional tone, grammar, and flow.")
    relevance: float = Field(description="Score for relevance (1.0 to 5.0) based on how directly the candidate answered the prompt.")
    structure: float = Field(description="Score for structure (1.0 to 5.0) based on organization of thoughts (e.g., STAR format for behavioral questions).")
    domain_knowledge: float = Field(description="Score for domain knowledge (1.0 to 5.0) based on professional procedures, terms, and policies.")
    justification_clarity: str = Field(description="Justification for clarity score.")
    justification_relevance: str = Field(description="Justification for relevance score.")
    justification_structure: str = Field(description="Justification for structure score.")
    justification_domain_knowledge: str = Field(description="Justification for domain knowledge score.")

class LLMScoringResult(BaseModel):
    scores: RubricScoreBreakdown = Field(description="The breakdown of scores across all rubric criteria.")
    general_feedback: str = Field(description="Constructive and professional overview feedback summarizing strengths and specific areas to improve.")

def get_llm():
    """
    Retrieves the ChatGoogleGenerativeAI or ChatOpenAI client if an API key is active.
    """
    gemini_key = os.getenv("GEMINI_API_KEY")
    if gemini_key and gemini_key != "your-gemini-api-key-here" and len(gemini_key.strip()) > 0:
        return ChatGoogleGenerativeAI(model="gemini-3.8-flash", temperature=0.2, google_api_key=gemini_key)
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key and api_key != "your-openai-api-key-here" and len(api_key.strip()) > 0:
        return ChatOpenAI(model="gpt-4o-mini", temperature=0.2, openai_api_key=api_key)
    return None

def score_answer_fallback(question_text: str, answer_text: str) -> Dict[str, Any]:
    """
    Heuristic mock evaluation to run without an active OpenAI API key.
    Calculates scores based on text length and keyword overlap.
    """
    answer_len = len(answer_text.strip())
    
    if answer_len == 0:
        return {
            "overall_score": 1.0,
            "feedback": "No answer was provided. To improve, make sure to write a detailed response that covers the situation, actions, and outcomes.",
            "criteria_scores": {
                "clarity": 1.0,
                "relevance": 1.0,
                "structure": 1.0,
                "domain_knowledge": 1.0
            }
        }
        
    # Heuristics
    words = answer_text.split()
    word_count = len(words)
    
    # Clarity heuristic based on word length
    if word_count < 10:
        clarity = 2.0
        clarity_just = "The answer is too brief to evaluate clarity properly."
    elif word_count < 30:
        clarity = 3.5
        clarity_just = "The response is clear but relatively brief."
    else:
        clarity = 4.5
        clarity_just = "The response is fluent and articulated in a professional tone."
        
    # Relevance heuristic based on matching keywords between question and answer
    q_words = set(question_text.lower().split())
    a_words = set(answer_text.lower().split())
    overlap = len(q_words.intersection(a_words))
    
    if overlap == 0:
        relevance = 2.0
        relevance_just = "The answer seems generic and does not share terminology with the question."
    elif overlap < 3:
        relevance = 3.5
        relevance_just = "The answer relates to the topic but could address the prompt's specifics more directly."
    else:
        relevance = 4.5
        relevance_just = "The response directly addresses the question and uses relevant context."
        
    # Structure heuristic based on transition words indicative of STAR structure
    star_words = ["first", "then", "because", "result", "situation", "happened", "after", "finally", "since", "so", "resolved", "action"]
    has_star = sum(1 for w in star_words if w in answer_text.lower())
    
    if has_star == 0:
        structure = 2.0
        structure_just = "The response is a single block of thoughts with little structural signaling."
    elif has_star < 3:
        structure = 3.5
        structure_just = "Basic logical flow is present, but could benefit from a clearer STAR (Situation, Task, Action, Result) structure."
    else:
        structure = 4.5
        structure_just = "Excellent structured flow with clear progression showing actions taken and the final result."
        
    # Domain knowledge heuristic based on key hospitality terminology
    domain_terms = ["guest", "hotel", "check", "room", "service", "customer", "procedure", "manager", "policy", "clean", "safety", "complaint", "upgrade"]
    domain_count = sum(1 for w in domain_terms if w in answer_text.lower())
    
    if domain_count == 0:
        domain_k = 2.0
        domain_k_just = "Lacks standard hospitality terminology or procedural references."
    elif domain_count < 3:
        domain_k = 3.5
        domain_k_just = "Includes basic customer-service terms, but could demonstrate deeper understanding of hospitality procedures."
    else:
        domain_k = 4.5
        domain_k_just = "Demonstrates good professional hospitality knowledge, mentioning guest recovery and service operations."
        
    # Calculate weighted average
    overall_score = round(
        (clarity * 0.20) + (relevance * 0.30) + (structure * 0.20) + (domain_k * 0.30), 2
    )
    
    feedback = (
        f"Offline/Mock Evaluation (No API Key detected):\n"
        f"- Clarity feedback: {clarity_just}\n"
        f"- Relevance feedback: {relevance_just}\n"
        f"- Structure feedback: {structure_just}\n"
        f"- Domain feedback: {domain_k_just}"
    )
    
    return {
        "overall_score": overall_score,
        "feedback": feedback,
        "criteria_scores": {
            "clarity": clarity,
            "relevance": relevance,
            "structure": structure,
            "domain_knowledge": domain_k
        }
    }

def score_answer(question_text: str, answer_text: str, ideal_points: List[str]) -> Dict[str, Any]:
    """
    Scores the candidate's answer against the rubric using LangChain.
    If the API key is not active, falls back to the heuristic evaluator.
    """
    llm = get_llm()
    if not llm:
        return score_answer_fallback(question_text, answer_text)
        
    # Load rubrics definitions
    rubrics_path = os.path.join("data", "rubrics.json")
    rubric_str = ""
    if os.path.exists(rubrics_path):
        try:
            with open(rubrics_path, "r", encoding="utf-8") as f:
                rubric_data = json.load(f)
                rubric_str = json.dumps(rubric_data, indent=2)
        except Exception:
            pass
            
    parser = JsonOutputParser(pydantic_object=LLMScoringResult)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", (
            "You are a strict, professional HR Interview Evaluator specializing in domain service roles (such as hospitality).\n"
            "Evaluate the candidate's response against the official scoring rubrics and reference points.\n"
            "Be fair but rigorous. You MUST score each criteria out of 5.0 (where 1.0 is poor, 3.0 is average, and 5.0 is outstanding).\n"
            "Return only a structured JSON object matching the requested schema.\n{format_instructions}"
        )),
        ("user", (
            "Interview Question:\n{question}\n\n"
            "Suggested Ideal Points to Cover:\n{ideal_points_str}\n\n"
            "Official Rubrics Reference:\n{rubric_str}\n\n"
            "Candidate's Answer:\n\"{answer}\"\n\n"
            "Analyze the answer. Calculate scores for clarity, relevance, structure, and domain_knowledge. "
            "Write specific justifications for each score and general feedback outlining strengths and improvements."
        ))
    ])
    
    chain = prompt | llm | parser
    
    try:
        ideal_str = "\n".join(f"- {p}" for p in ideal_points)
        result = chain.invoke({
            "question": question_text,
            "ideal_points_str": ideal_str,
            "rubric_str": rubric_str,
            "answer": answer_text,
            "format_instructions": parser.get_format_instructions()
        })
        
        scores = result["scores"]
        clarity = float(scores.get("clarity", 1.0))
        relevance = float(scores.get("relevance", 1.0))
        structure = float(scores.get("structure", 1.0))
        domain_k = float(scores.get("domain_knowledge", 1.0))
        
        # Mathematically calculate the weighted overall score
        overall = (clarity * 0.20) + (relevance * 0.30) + (structure * 0.20) + (domain_k * 0.30)
        overall_score = round(overall, 2)
        
        feedback_detail = (
            f"{result.get('general_feedback', '')}\n\n"
            f"**Criteria Breakdown:**\n"
            f"- **Clarity ({clarity}/5.0)**: {scores.get('justification_clarity', '')}\n"
            f"- **Relevance ({relevance}/5.0)**: {scores.get('justification_relevance', '')}\n"
            f"- **Structure ({structure}/5.0)**: {scores.get('justification_structure', '')}\n"
            f"- **Domain Knowledge ({domain_k}/5.0)**: {scores.get('justification_domain_knowledge', '')}"
        )
        
        return {
            "overall_score": overall_score,
            "feedback": feedback_detail,
            "criteria_scores": {
                "clarity": clarity,
                "relevance": relevance,
                "structure": structure,
                "domain_knowledge": domain_k
            }
        }
        
    except Exception as e:
        print(f"Error scoring answer with LangChain: {e}. Falling back to heuristics.")
        return score_answer_fallback(question_text, answer_text)

class FinalReportResult(BaseModel):
    summary: str = Field(description="A 2-3 sentence comprehensive summary of the candidate's performance across the entire interview.")
    strengths: List[str] = Field(description="List of 2-3 specific bullet points indicating strengths shown during the session.")
    weaknesses: List[str] = Field(description="List of 2-3 specific bullet points indicating areas of improvement or weaknesses.")

def generate_final_report_fallback(answers: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Offline/mock generator for the final report when OpenAI API is not active.
    Determines strengths and weaknesses based on average criteria scores.
    """
    if not answers:
        return {
            "summary": "No answers were submitted in this session. A summary cannot be generated.",
            "strengths": ["None identified (no answers provided)."],
            "weaknesses": ["None identified (no answers provided)."]
        }
        
    avg_clarity = sum(a["score_clarity"] for a in answers) / len(answers)
    avg_relevance = sum(a["score_relevance"] for a in answers) / len(answers)
    avg_structure = sum(a["score_structure"] for a in answers) / len(answers)
    avg_domain = sum(a["score_domain_knowledge"] for a in answers) / len(answers)
    
    avg_overall = sum(a["overall_score"] for a in answers) / len(answers)
    
    criteria_avgs = {
        "Clarity": avg_clarity,
        "Relevance": avg_relevance,
        "Structure": avg_structure,
        "Domain Knowledge": avg_domain
    }
    
    sorted_criteria = sorted(criteria_avgs.items(), key=lambda x: x[1])
    weakest_name, weakest_val = sorted_criteria[0]
    strongest_name, strongest_val = sorted_criteria[-1]
    
    # Map names to descriptive strings
    strength_map = {
        "Clarity": "Your spoken clarity and professional tone are strong. You communicate ideas clearly and with minimal filler language.",
        "Relevance": "You excel at staying on-topic, answering the specific scenarios asked without drifting into tangents.",
        "Structure": "Your response structure is highly logical, outlining the background, action steps, and outcomes systematically.",
        "Domain Knowledge": "You demonstrate solid domain-specific knowledge, correctly referencing policies, recovery strategies, and industry terms."
    }
    
    weakness_map = {
        "Clarity": "Work on articulation. Ensure your thoughts are fully formed before speaking to reduce hesitation and repetition.",
        "Relevance": "Try to address all components of the prompt. Focus your answers on details directly matching the questions.",
        "Structure": "Structure your answers using professional frameworks. For example, use the STAR model (Situation, Task, Action, Result) for behavioral questions.",
        "Domain Knowledge": "Expand your domain vocabulary and procedural knowledge. Review standard protocols for service recovery and guest safety."
    }
    
    summary_text = (
        f"Offline Report: The candidate completed the interview with an overall score of {avg_overall:.2f}/5.0. "
        f"They demonstrated their best performance in {strongest_name} (scoring {strongest_val:.1f}/5.0 average) "
        f"and had the most room for improvement in {weakest_name} (scoring {weakest_val:.1f}/5.0 average)."
    )
    
    strengths = [strength_map[strongest_name]]
    weaknesses = [weakness_map[weakest_name]]
    
    # Add a second strength/weakness if they exist
    second_strongest_name = sorted_criteria[-2][0]
    second_weakest_name = sorted_criteria[1][0]
    
    if second_strongest_name != strongest_name:
        strengths.append(strength_map[second_strongest_name])
    if second_weakest_name != weakest_name:
        weaknesses.append(weakness_map[second_weakest_name])
        
    return {
        "summary": summary_text,
        "strengths": strengths,
        "weaknesses": weaknesses
    }

def generate_final_report(answers: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Generates a final synthesized summary report using LangChain based on all session answers.
    """
    llm = get_llm()
    if not llm:
        return generate_final_report_fallback(answers)
        
    parser = JsonOutputParser(pydantic_object=FinalReportResult)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", (
            "You are a professional Interview Performance Analyst.\n"
            "Your task is to synthesize a final performance report based on the candidate's answers and their criteria scores.\n"
            "Provide constructive criticism and actionable feedback.\n"
            "Output strictly in JSON format matching the schema:\n{format_instructions}"
        )),
        ("user", (
            "Review the following record of interview questions, answers, and scores:\n"
            "{answers_str}\n\n"
            "Provide a coherent summary, listing specific strengths and concrete areas for improvement."
        ))
    ])
    
    # Format answers for prompt
    answers_str = ""
    for idx, ans in enumerate(answers):
        answers_str += f"Question {idx+1}: {ans['question_text']}\n"
        answers_str += f"Answer {idx+1}: {ans['answer_text']}\n"
        answers_str += f"Scores: Clarity={ans['score_clarity']}, Relevance={ans['score_relevance']}, Structure={ans['score_structure']}, Domain Knowledge={ans['score_domain_knowledge']}\n"
        answers_str += f"Feedback: {ans['feedback']}\n\n"
        
    chain = prompt | llm | parser
    
    try:
        response = chain.invoke({
            "answers_str": answers_str,
            "format_instructions": parser.get_format_instructions()
        })
        return {
            "summary": response.get("summary", ""),
            "strengths": response.get("strengths", []),
            "weaknesses": response.get("weaknesses", [])
        }
    except Exception as e:
        print(f"Error generating final report with LangChain: {e}. Falling back to rule-based report.")
        return generate_final_report_fallback(answers)

