import os
import json
import time
import requests
from datetime import datetime
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import plotly.express as px
import plotly.graph_objects as ob
from io import BytesIO
from dotenv import load_dotenv

# Load env variables
load_dotenv()

# Configuration
API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")

# Setup page layout
st.set_page_config(
    page_title="Domain Service Interview Simulator",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Premium Styling System
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&family=Plus+Jakarta+Sans:wght@300;400;500;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', sans-serif;
}

h1, h2, h3, h4 {
    font-family: 'Outfit', sans-serif;
    font-weight: 700;
}

/* Gradient Header */
.main-header {
    background: linear-gradient(135deg, #4f46e5 0%, #06b6d4 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    font-size: 3rem;
    font-weight: 800;
    margin-bottom: 0.5rem;
    text-align: center;
}

.sub-header {
    font-size: 1.2rem;
    color: #4b5563;
    text-align: center;
    margin-bottom: 2rem;
}

/* Glassmorphism Card Style */
.glass-card {
    background: rgba(255, 255, 255, 0.7);
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    border-radius: 16px;
    border: 1px solid rgba(229, 231, 235, 0.5);
    padding: 24px;
    box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.05), 0 4px 6px -2px rgba(0, 0, 0, 0.02);
    margin-bottom: 20px;
}

.metric-card {
    background: white;
    border-radius: 12px;
    padding: 16px;
    border: 1px solid #e5e7eb;
    text-align: center;
    box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
}

.metric-value {
    font-size: 2.2rem;
    font-weight: 800;
    color: #4f46e5;
    margin: 5px 0;
}

.metric-label {
    font-size: 0.85rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #6b7280;
}

/* Custom Alert Styles */
.strength-card {
    background-color: #ecfdf5;
    color: #065f46; /* High contrast dark green text */
    border-left: 5px solid #10b981;
    padding: 15px;
    border-radius: 8px;
    margin-bottom: 12px;
}

.weakness-card {
    background-color: #fffbeb;
    color: #92400e; /* High contrast dark brown text */
    border-left: 5px solid #f59e0b;
    padding: 15px;
    border-radius: 8px;
    margin-bottom: 12px;
}

.feedback-bubble {
    background-color: #f3f4f6;
    color: #1f2937; /* High contrast dark grey text */
    border-radius: 12px;
    padding: 18px;
    margin-top: 10px;
    border: 1px solid #e5e7eb;
}

/* Hover effects */
div[data-testid="stMetric"] {
    background: white;
    padding: 15px;
    border-radius: 12px;
    box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
    border: 1px solid #e5e7eb;
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}

div[data-testid="stMetric"]:hover {
    transform: translateY(-2px);
    box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
}
</style>
""", unsafe_allow_html=True)

# Helper function to generate PDF Report
def generate_pdf_report(report_data: dict) -> bytes:
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors

        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=40,
            leftMargin=40,
            topMargin=40,
            bottomMargin=40
        )
        
        styles = getSampleStyleSheet()
        
        # Define styles
        title_style = ParagraphStyle(
            'TitleStyle',
            parent=styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=24,
            textColor=colors.HexColor('#4f46e5'),
            spaceAfter=15,
            alignment=1 # Centered
        )
        
        section_heading = ParagraphStyle(
            'SectionHeading',
            parent=styles['Heading2'],
            fontName='Helvetica-Bold',
            fontSize=16,
            textColor=colors.HexColor('#0f172a'),
            spaceBefore=15,
            spaceAfter=10
        )
        
        body_style = ParagraphStyle(
            'BodyStyle',
            parent=styles['BodyText'],
            fontName='Helvetica',
            fontSize=10,
            leading=14,
            textColor=colors.HexColor('#334155')
        )
        
        feedback_style = ParagraphStyle(
            'FeedbackStyle',
            parent=body_style,
            textColor=colors.HexColor('#475569'),
            leftIndent=15
        )

        elements = []
        
        # Header
        elements.append(Paragraph("Domain Service Interview Simulator", title_style))
        elements.append(Paragraph(f"<b>Session ID:</b> {report_data['session_id']}", body_style))
        elements.append(Paragraph(f"<b>Domain:</b> {report_data['domain'].title()}", body_style))
        elements.append(Paragraph(f"<b>Date:</b> {datetime.fromisoformat(report_data['started_at'].replace('Z', '')).strftime('%Y-%m-%d %H:%M')}", body_style))
        elements.append(Paragraph(f"<b>Overall Weighted Score:</b> {report_data['overall_score']:.2f} / 5.00", body_style))
        elements.append(Spacer(1, 15))
        
        # Summary
        elements.append(Paragraph("Performance Summary", section_heading))
        elements.append(Paragraph(report_data['summary'], body_style))
        elements.append(Spacer(1, 10))
        
        # Strengths & Weaknesses
        elements.append(Paragraph("Key Strengths", section_heading))
        for strength in report_data.get('strengths', []):
            elements.append(Paragraph(f"• {strength}", body_style))
        elements.append(Spacer(1, 10))
        
        elements.append(Paragraph("Areas to Improve", section_heading))
        for weakness in report_data.get('weaknesses', []):
            elements.append(Paragraph(f"• {weakness}", body_style))
        elements.append(Spacer(1, 15))
        
        # Question Details
        elements.append(Paragraph("Detailed Question Breakdown", section_heading))
        for idx, ans in enumerate(report_data.get('answers', [])):
            elements.append(Paragraph(f"<b>Question {idx+1}:</b> {ans['question_text']}", body_style))
            elements.append(Spacer(1, 4))
            elements.append(Paragraph(f"<b>Answer:</b> <i>\"{ans['answer_text']}\"</i>", body_style))
            elements.append(Spacer(1, 4))
            
            # Table of Criteria
            data = [
                ["Clarity", "Relevance", "Structure", "Domain Knowledge", "Overall Score"],
                [
                    f"{ans['score_clarity']}/5", 
                    f"{ans['score_relevance']}/5", 
                    f"{ans['score_structure']}/5", 
                    f"{ans['score_domain_knowledge']}/5",
                    f"{ans['overall_score']}/5"
                ]
            ]
            t = Table(data, colWidths=[100, 100, 100, 120, 90])
            t.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#f1f5f9')),
                ('TEXTCOLOR', (0,0), (-1,0), colors.HexColor('#0f172a')),
                ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                ('FONTSIZE', (0,0), (-1,0), 9),
                ('BOTTOMPADDING', (0,0), (-1,0), 6),
                ('BACKGROUND', (0,1), (-1,-1), colors.HexColor('#f8fafc')),
                ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
                ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
                ('FONTSIZE', (0,1), (-1,-1), 9),
                ('TOPPADDING', (0,1), (-1,-1), 6),
                ('BOTTOMPADDING', (0,1), (-1,-1), 6),
            ]))
            elements.append(t)
            elements.append(Spacer(1, 6))
            elements.append(Paragraph(f"<b>Feedback:</b> {ans['feedback']}", feedback_style))
            elements.append(Spacer(1, 15))
            
        doc.build(elements)
        buffer.seek(0)
        return buffer.getvalue()
    except Exception as e:
        st.error(f"Failed to generate PDF Report: {e}")
        return b""

# State Initialization
if "page_state" not in st.session_state:
    st.session_state.page_state = "setup"  # setup, interviewing, feedback, report
if "session_id" not in st.session_state:
    st.session_state.session_id = None
if "questions" not in st.session_state:
    st.session_state.questions = []
if "current_question_index" not in st.session_state:
    st.session_state.current_question_index = 0
if "current_evaluation" not in st.session_state:
    st.session_state.current_evaluation = None
if "answers_count" not in st.session_state:
    st.session_state.answers_count = 0
if "selected_report_id" not in st.session_state:
    st.session_state.selected_report_id = None

# Sidebar Page Navigation
st.sidebar.markdown(
    "<div style='text-align: center;'><h2 style='color:#4f46e5;'>AGY Simulator</h2></div>", 
    unsafe_allow_html=True
)
page = st.sidebar.radio(
    "Navigation", 
    ["Practice Interview", "History & Dashboard", "About & Rubrics"]
)

# Query parameter processing removed in favor of native Streamlit state submit


# ----------------- PAGE: ABOUT & RUBRICS -----------------
if page == "About & Rubrics":
    st.markdown("<div class='main-header'>About & Scoring Rubrics</div>", unsafe_allow_html=True)
    st.markdown("""
    This Interview Simulator is designed to help you prepare for critical roles in service industries. 
    By combining **RAG (Retrieval-Augmented Generation)** over a tailored question database and detailed **Rubric Evaluation**, 
    you receive structural and qualitative grades to improve your communication and situational reasoning.
    """)
    
    st.markdown("### The Four Assessment Criteria")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("""
        <div class='glass-card'>
            <h4>📐 Clarity (Weight: 20%)</h4>
            <p>Measures your vocabulary, phrasing, professional tone, and minimal usage of filler words. Answers should be easy to follow and coherent.</p>
            <ul>
                <li><b>Score 1-2:</b> Scattered thoughts, disjointed grammar, or excessive pauses.</li>
                <li><b>Score 3-4:</b> Clear and easily understandable with minor flow improvements.</li>
                <li><b>Score 5:</b> Exceptionally articulate and professional.</li>
            </ul>
        </div>
        
        <div class='glass-card'>
            <h4>🎯 Relevance (Weight: 30%)</h4>
            <p>Measures how accurately and directly you answer the specific scenario or question prompt. Avoid wandering into tangents.</p>
            <ul>
                <li><b>Score 1-2:</b> Off-topic or ignores the question core.</li>
                <li><b>Score 3-4:</b> Directly answers, but misses some smaller details.</li>
                <li><b>Score 5:</b> Direct, thorough, and highly focused response.</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
        
    with col2:
        st.markdown("""
        <div class='glass-card'>
            <h4>🏗️ Structure (Weight: 20%)</h4>
            <p>Measures the logical organization of your thoughts. For behavioral prompts, we grade your use of the <b>STAR Method</b> (Situation, Task, Action, Result).</p>
            <ul>
                <li><b>Score 1-2:</b> Chaotic timeline or missing major result details.</li>
                <li><b>Score 3-4:</b> Recognizable beginning, middle, and end, but needs standard outline.</li>
                <li><b>Score 5:</b> Flawless narrative progression showing actions and clear outcomes.</li>
            </ul>
        </div>
        
        <div class='glass-card'>
            <h4>💼 Domain Knowledge (Weight: 30%)</h4>
            <p>Measures your grasp of service policies, compliance, guest recovery procedures, security protocols, and industry terminology.</p>
            <ul>
                <li><b>Score 1-2:</b> Relies on generic customer service lines without industry insight.</li>
                <li><b>Score 3-4:</b> Understands basic front-desk or food-safety rules.</li>
                <li><b>Score 5:</b> References advanced service recovery policies or technical safety metrics.</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

# ----------------- PAGE: PRACTICE INTERVIEW -----------------
elif page == "Practice Interview":
    
    # 1. SETUP STATE
    if st.session_state.page_state == "setup":
        st.markdown("<div class='main-header'>Domain Service Interview Simulator</div>", unsafe_allow_html=True)
        st.markdown("<div class='sub-header'>Practice and refine your customer-facing skills under timed conditions</div>", unsafe_allow_html=True)
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
            st.subheader("Interview Settings")
            
            domain = st.selectbox(
                "Select Interview Domain", 
                ["Hospitality", "Healthcare Administration (Coming soon)", "Public-Service Support (Coming soon)"],
                index=0
            )
            
            # Dynamic generation configs
            use_dynamic = st.toggle("Enable RAG Dynamic Questions", value=False, help="Uses AI retrieval over the questions bank to generate customized questions tailored to your target job description.")
            
            job_desc = ""
            if use_dynamic:
                job_desc = st.text_area(
                    "Job Description / Role Profile",
                    placeholder="Paste the target job description or role requirements here (e.g. 'Looking for a Front Desk Supervisor experienced in Opera PMS, handling VIP escorts, and conducting shift handovers...')",
                    height=180
                )
            
            num_qs = st.slider("Number of Questions", min_value=1, max_value=10, value=3)
            
            st.markdown("</div>", unsafe_allow_html=True)
            
        with col2:
            st.markdown("<div class='glass-card' style='height: 100%;'>", unsafe_allow_html=True)
            st.subheader("Quick Instructions")
            st.markdown("""
            - **Timed Flow**: Each question has a duration limit (e.g. 60-120 seconds).
            - **Auto-Submit**: When the timer runs out, whatever you have typed is sent for scoring.
            - **No Key Mode**: If no OpenAI API key is configured, the system evaluates your answer using offline heuristics.
            - **STAR Method**: Remember to structure your behavioral answers:
              - **S**ituation (Context)
              - **T**ask (Objective)
              - **A**ction (Your specific work)
              - **R**esult (Outcome/Impact)
            """)
            
            start_btn = st.button("🚀 Start Practice Session", use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)
            
        if start_btn:
            if use_dynamic and not job_desc.strip():
                st.error("Please supply a Job Description to enable dynamic RAG question generation.")
            else:
                with st.spinner("Initializing session and generating questions..."):
                    try:
                        res = requests.post(
                            f"{API_BASE_URL}/session/start",
                            json={
                                "domain": domain.lower().split()[0],
                                "job_description": job_desc if use_dynamic else None,
                                "use_dynamic_questions": use_dynamic,
                                "num_questions": num_qs
                            }
                        )
                        if res.status_code == 200:
                            data = res.json()
                            st.session_state.session_id = data["session_id"]
                            st.session_state.questions = data["questions"]
                            st.session_state.current_question_index = 0
                            st.session_state.answers_count = 0
                            st.session_state.current_evaluation = None
                            st.session_state.page_state = "interviewing"
                            st.rerun()
                        else:
                            st.error(f"Failed to start session: {res.text}")
                    except Exception as e:
                        st.error(f"Connection to backend failed. Make sure the FastAPI server is running. Error: {e}")

    # 2. INTERVIEWING STATE
    elif st.session_state.page_state == "interviewing":
        q_idx = st.session_state.current_question_index
        q_list = st.session_state.questions
        
        if q_idx >= len(q_list):
            st.session_state.page_state = "report"
            st.rerun()
            
        current_q = q_list[q_idx]
        
        # Display progress
        st.markdown(f"### Question {q_idx + 1} of {len(q_list)}")
        st.progress((q_idx) / len(q_list))
        
        # Display the question in a visually striking panel
        st.markdown(f"""
        <div class='glass-card' style='background: linear-gradient(to right, #f8fafc, #edf2f7); border-left: 6px solid #4f46e5;'>
            <span style='text-transform: uppercase; color: #4f46e5; font-size: 0.85rem; font-weight: bold;'>Category: {current_q['category'].upper()}</span>
            <h2 style='margin-top: 5px; color: #1e293b;'>{current_q['question']}</h2>
            <p style='color: #4b5563; font-style: italic; margin-bottom: 0;'>Recommended duration: {current_q.get('suggested_duration', 90)} seconds</p>
        </div>
        """, unsafe_allow_html=True)
        
        duration = current_q.get("suggested_duration", 90)
        
        st.subheader("Your Response")
        
        # Native Streamlit text area to guarantee state is held in Python memory
        ans_text = st.text_area(
            "Type your response here...",
            height=180,
            key=f"ans_text_{q_idx}",
            label_visibility="collapsed"
        )
        
        # Visual countdown timer. When it expires, it uses same-origin DOM access 
        # to find the native Streamlit button labeled "Submit Response" and clicks it.
        iframe_src = f"""
        <div style="font-family: 'Plus Jakarta Sans', sans-serif;">
            <div id="timer-box" style="display: flex; align-items: center; gap: 8px; background-color: #fef2f2; color: #dc2626; padding: 8px 14px; border-radius: 20px; font-weight: 600; font-size: 15px; border: 1px solid #fee2e2; width: fit-content;">
                <span style="font-size: 18px;">⏱️</span>
                <span>Time Remaining: <span id="secs">{duration}</span>s</span>
            </div>
        </div>
        <script>
        var count = {duration};
        var timer = setInterval(function() {{
            count--;
            var display = document.getElementById('secs');
            if(display) {{
                display.innerText = count;
            }}
            
            var box = document.getElementById('timer-box');
            if (count <= 15 && box) {{
                box.style.backgroundColor = '#fef2f2';
                box.style.borderColor = '#fca5a5';
                box.style.color = '#b91c1c';
                box.style.animation = 'pulse 1s infinite';
            }}
            
            if (count <= 0) {{
                clearInterval(timer);
                triggerTimeout();
            }}
        }}, 1000);
        
        function triggerTimeout() {{
            // Find parent Streamlit button and click it
            var buttons = window.parent.document.querySelectorAll('button');
            for (var i = 0; i < buttons.length; i++) {{
                if (buttons[i].textContent.trim().includes('Submit Response')) {{
                    buttons[i].click();
                    break;
                }}
            }}
        }}
        </script>
        <style>
        @keyframes pulse {{
            0% {{ opacity: 1; }}
            50% {{ opacity: 0.6; }}
            100% {{ opacity: 1; }}
        }}
        </style>
        """
        
        # Show timer and submit button
        col_timer, col_submit = st.columns([2, 1])
        with col_timer:
            components.html(iframe_src, height=60)
            
        with col_submit:
            submit_btn = st.button("Submit Response", type="primary", use_container_width=True)
            
        # Process native submit trigger
        if submit_btn:
            actual_ans = ans_text
            # If the user submitted empty or it was triggered by a timeout empty
            if not actual_ans.strip():
                actual_ans = "[No response typed - empty answer submitted]"
                
            with st.spinner("Analyzing your response against the rubric criteria..."):
                try:
                    res = requests.post(
                        f"{API_BASE_URL}/session/{st.session_state.session_id}/answer",
                        json={
                            "question_index": q_idx,
                            "answer_text": actual_ans,
                            "timer_expired": False  # Handled inside evaluations
                        }
                    )
                    if res.status_code == 200:
                        st.session_state.current_evaluation = res.json()
                        st.session_state.answers_count += 1
                        st.session_state.page_state = "feedback"
                        st.rerun()
                    else:
                        st.error(f"Server error: {res.text}")
                except Exception as e:
                    st.error(f"Error connecting to backend: {e}")
                    
        st.write("")
        if st.button("⚠️ Cancel / Return to Setup", use_container_width=True):
            st.session_state.page_state = "setup"
            st.rerun()

    # 3. FEEDBACK STATE
    elif st.session_state.page_state == "feedback":
        q_idx = st.session_state.current_question_index
        q_list = st.session_state.questions
        eval_data = st.session_state.current_evaluation
        
        st.markdown("<div class='main-header'>Question Feedback</div>", unsafe_allow_html=True)
        
        # Display Question
        st.markdown(f"""
        <div class='glass-card' style='border-left: 6px solid #4f46e5;'>
            <p style='color: #6b7280; font-size: 0.85rem; font-weight: bold; text-transform: uppercase; margin-bottom: 2px;'>Question {q_idx + 1}</p>
            <h3 style='margin: 0; color: #1e293b;'>{q_list[q_idx]['question']}</h3>
        </div>
        """, unsafe_allow_html=True)
        
        if eval_data:
            col1, col2 = st.columns([1, 2])
            
            with col1:
                st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
                st.markdown("<h4 style='text-align: center; color: #1f2937; margin-bottom: 15px;'>Criteria Grades</h4>", unsafe_allow_html=True)
                
                # Big score
                st.markdown(f"""
                <div class='metric-card' style='margin-bottom: 20px; background-color: #f8fafc;'>
                    <div class='metric-value' style='font-size: 3rem;'>{eval_data['overall_score']:.2f}<span style='font-size: 1.5rem; color:#6b7280;'>/5.0</span></div>
                    <div class='metric-label'>Weighted Score</div>
                </div>
                """, unsafe_allow_html=True)
                
                # Small Progress Bars for each criterion
                criteria = eval_data["criteria_scores"]
                for key, val in criteria.items():
                    st.write(f"**{key.replace('_', ' ').title()}** ({val}/5.0)")
                    st.progress(float(val) / 5.0)
                st.markdown("</div>", unsafe_allow_html=True)
                
            with col2:
                st.markdown("<div class='glass-card' style='height: 100%;'>", unsafe_allow_html=True)
                st.markdown("<h4>Detailed Evaluation</h4>", unsafe_allow_html=True)
                st.markdown(f"<div class='feedback-bubble'>{eval_data['feedback']}</div>", unsafe_allow_html=True)
                st.markdown("</div>", unsafe_allow_html=True)
        
        is_last = (q_idx + 1) == len(q_list)
        btn_text = "📊 View Final Session Report" if is_last else "➡️ Proceed to Next Question"
        
        st.write("")
        col_dummy, col_next = st.columns([3, 1])
        with col_next:
            if st.button(btn_text, use_container_width=True, type="primary"):
                if is_last:
                    st.session_state.page_state = "report"
                else:
                    st.session_state.current_question_index += 1
                    st.session_state.current_evaluation = None
                    st.session_state.page_state = "interviewing"
                st.rerun()

    # 4. FINAL REPORT STATE
    elif st.session_state.page_state == "report":
        st.markdown("<div class='main-header'>Performance Analysis Report</div>", unsafe_allow_html=True)
        st.markdown("<div class='sub-header'>Comprehensive evaluation and recommendations for your practice session</div>", unsafe_allow_html=True)
        
        with st.spinner("Generating final analysis..."):
            try:
                res = requests.get(f"{API_BASE_URL}/session/{st.session_state.session_id}/report")
                if res.status_code == 200:
                    report = res.json()
                    
                    # Dashboard Layout
                    col1, col2 = st.columns([1, 2])
                    
                    with col1:
                        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
                        st.markdown(f"""
                        <div class='metric-card' style='background-color:#faf5ff; border: 1px solid #e9d5ff;'>
                            <div class='metric-value' style='font-size: 3.5rem; color: #7c3aed;'>{report['overall_score']:.2f}<span style='font-size: 1.5rem; color:#6b7280;'>/5.0</span></div>
                            <div class='metric-label' style='color:#7c3aed;'>Session Grade</div>
                        </div>
                        """, unsafe_allow_html=True)
                        
                        st.write("")
                        st.markdown(f"**Domain:** {report['domain'].title()}")
                        st.markdown(f"**Questions Completed:** {len(report['answers'])}")
                        st.markdown(f"**Date:** {datetime.fromisoformat(report['started_at'].replace('Z', '')).strftime('%Y-%m-%d %H:%M')}")
                        if report.get("job_description"):
                            with st.expander("Target Job Description"):
                                st.write(report["job_description"])
                                
                        # Plotly Radar Chart (or Bar Chart as fallback for layout)
                        if report['answers']:
                            # Get averages
                            clarity_avg = sum(a['score_clarity'] for a in report['answers']) / len(report['answers'])
                            relevance_avg = sum(a['score_relevance'] for a in report['answers']) / len(report['answers'])
                            structure_avg = sum(a['score_structure'] for a in report['answers']) / len(report['answers'])
                            domain_avg = sum(a['score_domain_knowledge'] for a in report['answers']) / len(report['answers'])
                            
                            df_chart = pd.DataFrame({
                                "Criterion": ["Clarity", "Relevance", "Structure", "Domain Knowledge"],
                                "Average Score": [clarity_avg, relevance_avg, structure_avg, domain_avg]
                            })
                            
                            fig = px.bar(
                                df_chart, 
                                x="Criterion", 
                                y="Average Score", 
                                range_y=[0, 5],
                                color="Average Score",
                                color_continuous_scale="Purples",
                                title="Criteria Performance Overview"
                            )
                            fig.update_layout(showlegend=False, height=280, margin=dict(l=20, r=20, t=40, b=20))
                            st.plotly_chart(fig, use_container_width=True)
                            
                        st.markdown("</div>", unsafe_allow_html=True)
                        
                    with col2:
                        st.markdown("<div class='glass-card' style='height: 100%;'>", unsafe_allow_html=True)
                        st.subheader("Performance Summary")
                        st.write(report["summary"])
                        
                        st.write("")
                        col_str, col_weak = st.columns(2)
                        with col_str:
                            st.markdown("##### 🟢 Core Strengths")
                            for s_item in report.get("strengths", []):
                                st.markdown(f"<div class='strength-card'>{s_item}</div>", unsafe_allow_html=True)
                        with col_weak:
                            st.markdown("##### 🟡 Improvement Opportunities")
                            for w_item in report.get("weaknesses", []):
                                st.markdown(f"<div class='weakness-card'>{w_item}</div>", unsafe_allow_html=True)
                                
                        st.markdown("</div>", unsafe_allow_html=True)
                        
                    # Action Buttons
                    st.write("")
                    col_download, col_done = st.columns([1, 1])
                    
                    with col_download:
                        pdf_data = generate_pdf_report(report)
                        if pdf_data:
                            st.download_button(
                                label="📥 Download Detailed PDF Report",
                                data=pdf_data,
                                file_name=f"Interview_Report_{report['session_id'][:8]}.pdf",
                                mime="application/pdf",
                                use_container_width=True
                            )
                            
                    with col_done:
                        if st.button("🏁 Finish and Return to Setup", use_container_width=True, type="primary"):
                            st.session_state.page_state = "setup"
                            st.session_state.session_id = None
                            st.session_state.questions = []
                            st.rerun()
                            
                    # Question-by-Question breakdown
                    st.write("")
                    st.subheader("Detailed Q&A Log")
                    for idx, ans in enumerate(report["answers"]):
                        with st.expander(f"Question {idx+1}: {ans['question_text']}"):
                            st.markdown(f"**Your Response:**")
                            st.markdown(f"> *\"{ans['answer_text']}\"*")
                            if ans["timer_expired"]:
                                st.warning("⚠️ This answer was auto-submitted because the timer expired.")
                            
                            st.write("")
                            st.markdown("**Criteria Scores:**")
                            cols = st.columns(4)
                            cols[0].metric("Clarity", f"{ans['score_clarity']}/5.0")
                            cols[1].metric("Relevance", f"{ans['score_relevance']}/5.0")
                            cols[2].metric("Structure", f"{ans['score_structure']}/5.0")
                            cols[3].metric("Domain Knowledge", f"{ans['score_domain_knowledge']}/5.0")
                            
                            st.write("")
                            st.markdown("**Scoring Feedback / Justification:**")
                            st.markdown(ans["feedback"])

                else:
                    st.error(f"Failed to compile session report: {res.text}")
            except Exception as e:
                st.error(f"Error fetching report: {e}")

# ----------------- PAGE: HISTORY & DASHBOARD -----------------
elif page == "History & Dashboard":
    st.markdown("<div class='main-header'>Performance History</div>", unsafe_allow_html=True)
    st.markdown("<div class='sub-header'>Browse past sessions and monitor your progress trends</div>", unsafe_allow_html=True)
    
    try:
        res = requests.get(f"{API_BASE_URL}/history")
        if res.status_code == 200:
            history = res.json()
            
            if not history:
                st.info("No past sessions found. Start a mock practice session to generate history records.")
            else:
                # Prepare data frame
                data_list = []
                for item in history:
                    if item["overall_score"] is not None:
                        # Clean date formatting
                        date_parsed = datetime.fromisoformat(item["started_at"].replace("Z", ""))
                        data_list.append({
                            "Session ID": item["id"],
                            "Timestamp": date_parsed,
                            "Domain": item["domain"].title(),
                            "Role / Job": item["job_description"] if item["job_description"] else "Standard",
                            "Overall Score": round(item["overall_score"], 2),
                            "Questions": item["question_count"]
                        })
                
                df = pd.DataFrame(data_list)
                
                # Trend Chart
                if len(df) > 0:
                    st.subheader("Score Progression Trend")
                    # Sort by date for plotting
                    df_sorted = df.sort_values("Timestamp")
                    
                    fig = px.line(
                        df_sorted, 
                        x="Timestamp", 
                        y="Overall Score", 
                        markers=True,
                        range_y=[1, 5.2],
                        title="Weighted Average Grade Progress",
                        labels={"Timestamp": "Date of Attempt", "Overall Score": "Weighted Score (out of 5.0)"}
                    )
                    fig.update_layout(height=350, template="plotly_white")
                    fig.update_traces(line_color="#4f46e5", marker=dict(size=8, color="#06b6d4"))
                    st.plotly_chart(fig, use_container_width=True)
                    
                    # Sessions List Table
                    st.write("")
                    st.subheader("Past Interview Attempts")
                    
                    # Custom selection column
                    col_grid, col_review = st.columns([2, 1])
                    
                    with col_grid:
                        # Format list for visual display table
                        df_display = df.copy()
                        df_display["Timestamp"] = df_display["Timestamp"].dt.strftime("%Y-%m-%d %H:%M")
                        
                        # Renders clean select box
                        selected_sess_id = st.selectbox(
                            "Select a past session to review full report",
                            options=df_display["Session ID"].tolist(),
                            format_func=lambda x: f"{df_display[df_display['Session ID'] == x]['Timestamp'].values[0]} - {df_display[df_display['Session ID'] == x]['Role / Job'].values[0]} ({df_display[df_display['Session ID'] == x]['Overall Score'].values[0]}/5)"
                        )
                        
                        st.dataframe(
                            df_display[["Timestamp", "Domain", "Role / Job", "Overall Score", "Questions"]],
                            use_container_width=True,
                            hide_index=True
                        )
                        
                    with col_review:
                        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
                        st.markdown("<h5>Selected Session Actions</h5>")
                        st.write(f"Session ID: `{selected_sess_id[:8]}`")
                        
                        if st.button("🔍 Load Full Performance Report", use_container_width=True, type="primary"):
                            st.session_state.session_id = selected_sess_id
                            st.session_state.page_state = "report"
                            st.rerun()
                            
                        # Quick PDF Download from history
                        with st.spinner("Preparing PDF..."):
                            rep_res = requests.get(f"{API_BASE_URL}/session/{selected_sess_id}/report")
                            if rep_res.status_code == 200:
                                rep_data = rep_res.json()
                                pdf_data = generate_pdf_report(rep_data)
                                if pdf_data:
                                    st.download_button(
                                        label="📥 Download PDF directly",
                                        data=pdf_data,
                                        file_name=f"Interview_Report_{selected_sess_id[:8]}.pdf",
                                        mime="application/pdf",
                                        use_container_width=True
                                    )
                        st.markdown("</div>", unsafe_allow_html=True)
                else:
                    st.info("Complete an interview session to build progress history.")
        else:
            st.error(f"Failed to fetch history: {res.text}")
    except Exception as e:
        st.error(f"Error connecting to FastAPI backend: {e}")
