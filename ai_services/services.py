import json
import os
import urllib.request
from groq import Groq
from openai import OpenAI
from dotenv import dotenv_values, load_dotenv

load_dotenv()

client = None
openai_client = None
GROQ_MODEL = "llama-3.3-70b-versatile"
OPENAI_MODEL = os.getenv('OPENAI_CHAT_MODEL', 'gpt-4o-mini')


def _read_env_var(key):
    value = os.getenv(key)
    if value is None:
        values = dotenv_values(os.path.join(os.path.dirname(__file__), '..', '.env'))
        value = values.get(key)
    if value is None:
        return None
    return str(value).strip()


def _get_groq_client():
    global client
    api_key = _read_env_var('GROQ_API_KEY')
    if not api_key:
        raise ValueError('GROQ_API_KEY is not configured.')
    if client is None:
        client = Groq(api_key=api_key)
    return client


def _get_openai_client():
    global openai_client
    api_key = _read_env_var('OPENAI_API_KEY')
    if not api_key:
        raise ValueError('OPENAI_API_KEY is not configured.')
    if openai_client is None:
        openai_client = OpenAI(api_key=api_key)
    return openai_client


def _chat_with_gemini(messages, json_mode=False):
    api_key = _read_env_var('GEMINI_API_KEY')
    if not api_key:
        raise ValueError('GEMINI_API_KEY is not configured.')

    model = 'gemini-2.0-flash'
    prompt = '\n'.join([f"{message['role']}: {message['content']}" for message in messages])
    payload = {'contents': [{'parts': [{'text': prompt}]}]}
    if json_mode:
        payload['generationConfig'] = {'responseMimeType': 'application/json'}

    request = urllib.request.Request(
        f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}',
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'},
        method='POST',
    )
    with urllib.request.urlopen(request) as response:
        result = json.loads(response.read().decode('utf-8'))

    return result['candidates'][0]['content']['parts'][0]['text']


def _chat(messages, json_mode=False, provider='groq'):
    provider = (provider or 'groq').lower()
    if provider == 'openai':
        openai_client = _get_openai_client()
        kwargs = {'model': OPENAI_MODEL, 'messages': messages}
        if json_mode:
            kwargs['response_format'] = {'type': 'json_object'}
        response = openai_client.chat.completions.create(**kwargs)
        return response.choices[0].message.content

    if provider == 'gemini':
        return _chat_with_gemini(messages, json_mode=json_mode)

    groq_client = _get_groq_client()
    kwargs = {'model': GROQ_MODEL, 'messages': messages}
    if json_mode:
        kwargs['response_format'] = {'type': 'json_object'}
    response = groq_client.chat.completions.create(**kwargs)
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


def career_chat(messages, user_context, provider='groq'):
    system_prompt = f"""You are an AI Career Copilot assistant helping users with their career journey.

User Context:
- Resume Skills: {user_context.get('skills', 'Not provided')}
- Total Applications: {user_context.get('total_applications', 0)}
- Recent Job Roles Applied: {user_context.get('recent_roles', 'None')}

Be specific, actionable, and encouraging. Keep responses concise."""

    chat_messages = [{"role": "system", "content": system_prompt}] + messages
    return _chat(chat_messages, provider=provider)
