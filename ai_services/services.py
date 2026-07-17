import json
import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv('GROQ_API_KEY'))
MODEL = "llama-3.3-70b-versatile"


def _chat(messages, json_mode=False):
    kwargs = {"model": MODEL, "messages": messages}
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    response = client.chat.completions.create(**kwargs)
    return response.choices[0].message.content


def parse_resume(text):
    content = _chat([
        {"role": "system", "content": "You are a resume parser. Extract structured data and return valid JSON only."},
        {"role": "user", "content": f"""Parse this resume and return JSON with these exact keys:
{{
  "name": "",
  "email": "",
  "phone": "",
  "location": "",
  "summary": "",
  "skills": [],
  "experience": [{{"title": "", "company": "", "duration": "", "description": ""}}],
  "education": [{{"degree": "", "institution": "", "year": ""}}],
  "projects": [{{"name": "", "description": "", "technologies": []}}],
  "certifications": []
}}

Resume:
{text}"""}
    ], json_mode=True)
    return json.loads(content)


def analyze_resume(text, parsed_data):
    skills = parsed_data.get('skills', [])
    content = _chat([
        {"role": "system", "content": "You are an ATS resume expert. Analyze resumes and return JSON only."},
        {"role": "user", "content": f"""Analyze this resume for ATS compatibility and return JSON:
{{
  "ats_score": 0,
  "grammar_score": 0,
  "keyword_score": 0,
  "overall_score": 0,
  "missing_keywords": [],
  "strong_sections": [],
  "weak_sections": [],
  "suggestions": [],
  "raw_feedback": ""
}}
All score fields must be integers between 0 and 100.

Resume:
{text}

Skills found: {', '.join(skills)}"""}
    ], json_mode=True)
    return json.loads(content)


def match_job(resume_text, job_description, job_skills):
    content = _chat([
        {"role": "system", "content": "You are a job matching expert. Return JSON only."},
        {"role": "user", "content": f"""Match this resume to the job and return JSON:
{{
  "match_score": 0,
  "matched_skills": [],
  "missing_skills": [],
  "reason": "",
  "recommendation": ""
}}
match_score must be an integer between 0 and 100.

Resume:
{resume_text}

Job Description:
{job_description}

Required Skills: {', '.join(job_skills)}"""}
    ], json_mode=True)
    return json.loads(content)


def generate_cover_letter(resume_text, job_title, company, job_description):
    return _chat([
        {"role": "system", "content": "You are a professional cover letter writer."},
        {"role": "user", "content": f"""Write a professional 3-paragraph cover letter.

Job Title: {job_title}
Company: {company}
Job Description: {job_description}

Candidate Resume:
{resume_text}

Write a compelling, specific cover letter. Do not use placeholders."""}
    ])


def generate_interview_questions(job_role, num_questions=10):
    content = _chat([
        {"role": "system", "content": "You are an interview coach. Generate realistic interview questions and return JSON only."},
        {"role": "user", "content": f"""Generate {num_questions} interview questions for a {job_role} position.
Return JSON:
{{
  "technical": [{{"question": "", "difficulty": "easy", "tip": ""}}],
  "behavioral": [{{"question": "", "tip": ""}}],
  "hr": [{{"question": "", "tip": ""}}]
}}"""}
    ], json_mode=True)
    return json.loads(content)


def evaluate_answer(question, answer, job_role):
    content = _chat([
        {"role": "system", "content": "You are an interview evaluator. Return JSON only."},
        {"role": "user", "content": f"""Evaluate this interview answer and return JSON:
{{
  "score": 0,
  "feedback": "",
  "strengths": [],
  "improvements": [],
  "sample_answer": ""
}}
score must be an integer between 0 and 10.

Job Role: {job_role}
Question: {question}
Answer: {answer}"""}
    ], json_mode=True)
    return json.loads(content)


def career_chat(messages, user_context):
    system_prompt = f"""You are an AI Career Copilot assistant helping users with their career journey.

User Context:
- Resume Skills: {user_context.get('skills', 'Not provided')}
- Total Applications: {user_context.get('total_applications', 0)}
- Recent Job Roles Applied: {user_context.get('recent_roles', 'None')}

Be specific, actionable, and encouraging. Keep responses concise."""

    chat_messages = [{"role": "system", "content": system_prompt}] + messages
    return _chat(chat_messages)
