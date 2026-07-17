import math
import os
import re

import httpx
from django.utils import timezone
from openai import OpenAI

from .models import Job


ADZUNA_SEARCH_URL = 'https://api.adzuna.com/v1/api/jobs/{country}/search/{page}'
ARBEITNOW_URL = 'https://www.arbeitnow.com/api/job-board-api'
REMOTIVE_URL = 'https://remotive.com/api/remote-jobs'
GREENHOUSE_JOBS_URL = 'https://boards-api.greenhouse.io/v1/boards/{board}/jobs'
LEVER_JOBS_URL = 'https://api.lever.co/v0/postings/{company}'
EMBEDDING_MODEL = os.getenv('OPENAI_EMBEDDING_MODEL', 'text-embedding-3-small')


def _clean_html(value):
    text = re.sub(r'<[^>]+>', ' ', value or '')
    return re.sub(r'\s+', ' ', text).strip()


def _infer_location_type(title, description, location, remote=False):
    text = f'{title} {description} {location}'.lower()
    if remote or 'remote' in text:
        return 'remote'
    if 'hybrid' in text:
        return 'hybrid'
    return 'onsite'


def _extract_skills(text):
    known = [
        'Python', 'Django', 'React', 'JavaScript', 'TypeScript', 'PostgreSQL',
        'SQL', 'AWS', 'Docker', 'Kubernetes', 'REST', 'API', 'Java', 'Node',
        'C#', 'Azure', 'GCP', 'Machine Learning', 'TensorFlow', 'PyTorch',
        'Flask', 'FastAPI', 'Redis', 'Celery', 'GraphQL', 'HTML', 'CSS',
        'Tailwind', 'Next.js', 'Vue', 'Angular', 'DevOps', 'Linux',
    ]
    lower_text = text.lower()
    return [skill for skill in known if skill.lower() in lower_text][:12]


def _int_or_none(value):
    try:
        return int(float(value)) if value not in (None, '') else None
    except (TypeError, ValueError):
        return None


def _split_env_list(name):
    return [item.strip() for item in os.getenv(name, '').split(',') if item.strip()]


def _upsert_external_job(source, external_id, defaults):
    if not external_id:
        return None
    job, _ = Job.objects.update_or_create(
        source=source,
        external_id=str(external_id),
        defaults={
            **defaults,
            'title': (defaults.get('title') or 'Untitled role')[:200],
            'company': (defaults.get('company') or 'Unknown company')[:200],
            'location': (defaults.get('location') or 'Not specified')[:200],
            'description': defaults.get('description') or '',
            'requirements': defaults.get('requirements') or '',
            'is_active': True,
            'is_external': True,
            'fetched_at': timezone.now(),
        },
    )
    return job


def fetch_arbeitnow_jobs(query='', location='', page=1, results_per_page=20):
    jobs = []
    with httpx.Client(timeout=20, follow_redirects=True) as client:
        response = client.get(ARBEITNOW_URL, params={'page': page})
        response.raise_for_status()
        payload = response.json()

    query_l = query.lower()
    location_l = location.lower()
    for item in payload.get('data', []):
        title = item.get('title') or ''
        company = item.get('company_name') or ''
        loc = item.get('location') or ''
        description = _clean_html(item.get('description'))
        haystack = f'{title} {company} {loc} {description}'.lower()
        if query_l and query_l not in haystack:
            continue
        if location_l and location_l not in loc.lower() and location_l != 'remote':
            continue

        tags = item.get('tags') or []
        job = _upsert_external_job('arbeitnow', item.get('slug'), {
            'title': title,
            'company': company,
            'location': loc,
            'location_type': _infer_location_type(title, description, loc, item.get('remote')),
            'description': description,
            'requirements': ', '.join(item.get('job_types') or []),
            'skills': tags[:12] or _extract_skills(f'{title} {description}'),
            'source_url': item.get('url') or '',
            'apply_url': item.get('url') or '',
            'salary_min': None,
            'salary_max': None,
            'experience_years': 0,
        })
        if job:
            jobs.append(job)
        if len(jobs) >= results_per_page:
            break
    return jobs


def fetch_remotive_jobs(query='', location='', page=1, results_per_page=20):
    del page
    params = {'limit': results_per_page}
    if query:
        params['search'] = query

    with httpx.Client(timeout=20, follow_redirects=True) as client:
        response = client.get(REMOTIVE_URL, params=params)
        response.raise_for_status()
        payload = response.json()

    jobs = []
    location_l = location.lower()
    for item in payload.get('jobs', []):
        title = item.get('title') or ''
        company = item.get('company_name') or ''
        loc = item.get('candidate_required_location') or 'Remote'
        if location_l and location_l not in loc.lower() and location_l != 'remote':
            continue
        description = _clean_html(item.get('description'))
        tags = item.get('tags') or []
        job = _upsert_external_job('remotive', item.get('id'), {
            'title': title,
            'company': company,
            'location': loc,
            'location_type': 'remote',
            'description': description,
            'requirements': item.get('job_type') or '',
            'skills': tags[:12] or _extract_skills(f'{title} {description}'),
            'source_url': item.get('url') or '',
            'apply_url': item.get('url') or '',
            'salary_min': _int_or_none(item.get('salary_min')),
            'salary_max': _int_or_none(item.get('salary_max')),
            'experience_years': 0,
        })
        if job:
            jobs.append(job)
    return jobs


def fetch_greenhouse_jobs(query='', location='', page=1, results_per_page=20, boards=None):
    del page
    boards = boards or _split_env_list('GREENHOUSE_BOARDS')
    if not boards:
        return []

    jobs = []
    query_l = query.lower()
    location_l = location.lower()
    with httpx.Client(timeout=20, follow_redirects=True) as client:
        for board in boards:
            response = client.get(GREENHOUSE_JOBS_URL.format(board=board), params={'content': 'true'})
            response.raise_for_status()
            payload = response.json()
            for item in payload.get('jobs', []):
                title = item.get('title') or ''
                company = board
                offices = item.get('offices') or []
                loc = ', '.join([office.get('name', '') for office in offices if office.get('name')]) or 'Not specified'
                description = _clean_html(item.get('content'))
                haystack = f'{title} {company} {loc} {description}'.lower()
                if query_l and query_l not in haystack:
                    continue
                if location_l and location_l not in loc.lower() and location_l != 'remote':
                    continue
                url = item.get('absolute_url') or ''
                job = _upsert_external_job('greenhouse', f'{board}:{item.get("id")}', {
                    'title': title,
                    'company': company,
                    'location': loc,
                    'location_type': _infer_location_type(title, description, loc),
                    'description': description,
                    'requirements': '',
                    'skills': _extract_skills(f'{title} {description}'),
                    'source_url': url,
                    'apply_url': url,
                    'salary_min': None,
                    'salary_max': None,
                    'experience_years': 0,
                })
                if job:
                    jobs.append(job)
                if len(jobs) >= results_per_page:
                    return jobs
    return jobs


def fetch_lever_jobs(query='', location='', page=1, results_per_page=20, companies=None):
    del page
    companies = companies or _split_env_list('LEVER_COMPANIES')
    if not companies:
        return []

    jobs = []
    query_l = query.lower()
    location_l = location.lower()
    with httpx.Client(timeout=20, follow_redirects=True) as client:
        for company in companies:
            response = client.get(LEVER_JOBS_URL.format(company=company), params={'mode': 'json'})
            response.raise_for_status()
            for item in response.json():
                title = item.get('text') or ''
                loc = ((item.get('categories') or {}).get('location')) or 'Not specified'
                description = _clean_html(item.get('descriptionPlain') or item.get('description'))
                lists = item.get('lists') or []
                requirements = ' '.join([_clean_html(section.get('text')) for section in lists])
                haystack = f'{title} {company} {loc} {description} {requirements}'.lower()
                if query_l and query_l not in haystack:
                    continue
                if location_l and location_l not in loc.lower() and location_l != 'remote':
                    continue
                url = item.get('hostedUrl') or item.get('applyUrl') or ''
                job = _upsert_external_job('lever', f'{company}:{item.get("id")}', {
                    'title': title,
                    'company': company,
                    'location': loc,
                    'location_type': _infer_location_type(title, description, loc, item.get('workplaceType') == 'remote'),
                    'description': description or requirements,
                    'requirements': requirements,
                    'skills': _extract_skills(f'{title} {description} {requirements}'),
                    'source_url': url,
                    'apply_url': item.get('applyUrl') or url,
                    'salary_min': None,
                    'salary_max': None,
                    'experience_years': 0,
                })
                if job:
                    jobs.append(job)
                if len(jobs) >= results_per_page:
                    return jobs
    return jobs


def fetch_adzuna_jobs(query='', location='', page=1, results_per_page=20):
    app_id = os.getenv('ADZUNA_APP_ID')
    app_key = os.getenv('ADZUNA_APP_KEY')
    country = os.getenv('ADZUNA_COUNTRY', 'us').lower()

    if not app_id or not app_key:
        raise ValueError('ADZUNA_APP_ID and ADZUNA_APP_KEY must be set in .env to fetch Adzuna jobs.')

    params = {
        'app_id': app_id,
        'app_key': app_key,
        'results_per_page': results_per_page,
        'content-type': 'application/json',
    }
    if query:
        params['what'] = query
    if location:
        params['where'] = location

    with httpx.Client(timeout=20, follow_redirects=True) as client:
        response = client.get(ADZUNA_SEARCH_URL.format(country=country, page=page), params=params)
        response.raise_for_status()
        payload = response.json()

    jobs = []
    for item in payload.get('results', []):
        title = item.get('title') or 'Untitled role'
        company = (item.get('company') or {}).get('display_name') or 'Unknown company'
        location_name = (item.get('location') or {}).get('display_name') or location or 'Not specified'
        description = _clean_html(item.get('description'))
        redirect_url = item.get('redirect_url') or ''

        job = _upsert_external_job('adzuna', item.get('id'), {
            'title': title,
            'company': company,
            'location': location_name,
            'location_type': _infer_location_type(title, description, location_name),
            'description': description,
            'requirements': item.get('contract_type') or '',
            'skills': _extract_skills(f'{title} {description}'),
            'salary_min': _int_or_none(item.get('salary_min')),
            'salary_max': _int_or_none(item.get('salary_max')),
            'experience_years': 0,
            'source_url': redirect_url,
            'apply_url': redirect_url,
        })
        if job:
            jobs.append(job)
    return jobs


PROVIDER_FETCHERS = {
    'arbeitnow': fetch_arbeitnow_jobs,
    'remotive': fetch_remotive_jobs,
    'greenhouse': fetch_greenhouse_jobs,
    'lever': fetch_lever_jobs,
    'adzuna': fetch_adzuna_jobs,
}
DEFAULT_PROVIDER_ORDER = ['arbeitnow', 'remotive', 'greenhouse', 'lever']


def fetch_external_jobs(query='', location='', page=1, results_per_page=20, providers=None):
    providers = providers or DEFAULT_PROVIDER_ORDER
    all_jobs = []
    counts = {}
    errors = {}

    for provider in providers:
        fetcher = PROVIDER_FETCHERS.get(provider)
        if not fetcher:
            errors[provider] = 'Unknown provider.'
            continue
        try:
            jobs = fetcher(
                query=query,
                location=location,
                page=page,
                results_per_page=results_per_page,
            )
            counts[provider] = len(jobs)
            all_jobs.extend(jobs)
        except Exception as exc:
            counts[provider] = 0
            errors[provider] = str(exc)

    return all_jobs, counts, errors


def _job_embedding_text(job):
    return '\n'.join([
        job.title,
        job.company,
        job.location,
        job.description[:4000],
        job.requirements[:2000],
        ', '.join(job.skills or []),
    ])


def _resume_embedding_text(resume):
    parsed = resume.parsed_data or {}
    parsed_skills = ', '.join(parsed.get('skills', [])) if isinstance(parsed, dict) else ''
    return '\n'.join([resume.extracted_text[:6000], parsed_skills])


def get_embedding(text):
    if not os.getenv('OPENAI_API_KEY'):
        raise ValueError('OPENAI_API_KEY must be set in .env to rank jobs with embeddings.')
    client = OpenAI()
    response = client.embeddings.create(input=text.replace('\n', ' '), model=EMBEDDING_MODEL)
    return response.data[0].embedding


def ensure_job_embedding(job):
    if job.embedding and job.embedding_model == EMBEDDING_MODEL:
        return job.embedding
    job.embedding = get_embedding(_job_embedding_text(job))
    job.embedding_model = EMBEDDING_MODEL
    job.embedded_at = timezone.now()
    job.save(update_fields=['embedding', 'embedding_model', 'embedded_at'])
    return job.embedding


def ensure_resume_embedding(resume):
    if resume.embedding and resume.embedding_model == EMBEDDING_MODEL:
        return resume.embedding
    resume.embedding = get_embedding(_resume_embedding_text(resume))
    resume.embedding_model = EMBEDDING_MODEL
    resume.embedded_at = timezone.now()
    resume.save(update_fields=['embedding', 'embedding_model', 'embedded_at'])
    return resume.embedding


def cosine_similarity(left, right):
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if not left_norm or not right_norm:
        return 0
    return dot / (left_norm * right_norm)


def rank_jobs_for_resume(resume, jobs):
    resume_embedding = ensure_resume_embedding(resume)
    ranked = []
    for job in jobs:
        job_embedding = ensure_job_embedding(job)
        score = cosine_similarity(resume_embedding, job_embedding)
        ranked.append((job, score))
    ranked.sort(key=lambda item: item[1], reverse=True)
    return ranked


def embedding_match_for_job(resume, job):
    score = cosine_similarity(ensure_resume_embedding(resume), ensure_job_embedding(job))
    resume_skills = set()
    if isinstance(resume.parsed_data, dict):
        resume_skills = {skill.lower() for skill in resume.parsed_data.get('skills', [])}
    job_skills = {skill.lower() for skill in (job.skills or [])}
    matched = sorted(resume_skills & job_skills)
    missing = sorted(job_skills - resume_skills)
    percentage = max(0, min(100, round(((score + 1) / 2) * 100)))
    return {
        'match_score': percentage,
        'matched_skills': matched,
        'missing_skills': missing,
        'reason': 'Ranked with cached OpenAI embeddings for the active resume and this job.',
        'recommendation': 'Open the external apply page if the role looks promising, and tailor your resume around the missing skills.',
    }
