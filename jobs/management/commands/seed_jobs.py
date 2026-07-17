from django.core.management.base import BaseCommand
from jobs.models import Job

SAMPLE_JOBS = [
    {
        "title": "Backend Python Developer",
        "company": "TechCorp Inc.",
        "location": "San Francisco, CA",
        "location_type": "hybrid",
        "description": "We are looking for a skilled Backend Python Developer to join our team. You will design and implement scalable REST APIs, work with PostgreSQL databases, and collaborate with frontend teams.",
        "requirements": "3+ years Python experience, Django/FastAPI, PostgreSQL, REST APIs, Git",
        "skills": ["Python", "Django", "PostgreSQL", "REST APIs", "Git", "Docker"],
        "salary_min": 100000, "salary_max": 140000, "experience_years": 3,
    },
    {
        "title": "Full Stack Developer",
        "company": "StartupXYZ",
        "location": "New York, NY",
        "location_type": "remote",
        "description": "Join our fast-growing startup as a Full Stack Developer. Build features end-to-end using React and Django. Work in an agile environment with a talented team.",
        "requirements": "React, Django, Python, JavaScript, PostgreSQL, AWS",
        "skills": ["React", "Django", "Python", "JavaScript", "PostgreSQL", "AWS"],
        "salary_min": 90000, "salary_max": 130000, "experience_years": 2,
    },
    {
        "title": "AI/ML Engineer",
        "company": "AI Solutions Ltd.",
        "location": "Austin, TX",
        "location_type": "onsite",
        "description": "We need an AI/ML Engineer to develop and deploy machine learning models. Experience with OpenAI APIs, LangChain, and Python ML libraries required.",
        "requirements": "Python, TensorFlow/PyTorch, OpenAI API, LangChain, MLOps",
        "skills": ["Python", "TensorFlow", "PyTorch", "OpenAI", "LangChain", "MLOps", "Docker"],
        "salary_min": 130000, "salary_max": 180000, "experience_years": 4,
    },
    {
        "title": "Frontend React Developer",
        "company": "DesignFirst Co.",
        "location": "Seattle, WA",
        "location_type": "remote",
        "description": "Build beautiful, responsive UIs using React and Tailwind CSS. Work closely with designers and backend engineers to deliver exceptional user experiences.",
        "requirements": "React, TypeScript, Tailwind CSS, REST APIs, Git",
        "skills": ["React", "TypeScript", "Tailwind CSS", "JavaScript", "REST APIs", "Git"],
        "salary_min": 85000, "salary_max": 120000, "experience_years": 2,
    },
    {
        "title": "DevOps Engineer",
        "company": "CloudBase Systems",
        "location": "Chicago, IL",
        "location_type": "hybrid",
        "description": "Manage and improve our cloud infrastructure on AWS. Implement CI/CD pipelines, containerize applications with Docker and Kubernetes.",
        "requirements": "AWS, Docker, Kubernetes, CI/CD, Terraform, Linux",
        "skills": ["AWS", "Docker", "Kubernetes", "Terraform", "CI/CD", "Linux", "Python"],
        "salary_min": 110000, "salary_max": 155000, "experience_years": 4,
    },
    {
        "title": "Data Engineer",
        "company": "DataFlow Analytics",
        "location": "Boston, MA",
        "location_type": "remote",
        "description": "Design and maintain data pipelines, ETL processes, and data warehouses. Work with large datasets and ensure data quality and availability.",
        "requirements": "Python, SQL, Apache Spark, Airflow, AWS, PostgreSQL",
        "skills": ["Python", "SQL", "Apache Spark", "Airflow", "AWS", "PostgreSQL", "ETL"],
        "salary_min": 105000, "salary_max": 145000, "experience_years": 3,
    },
    {
        "title": "Django REST API Developer",
        "company": "WebServices Pro",
        "location": "Remote",
        "location_type": "remote",
        "description": "Build and maintain RESTful APIs using Django REST Framework. Implement JWT authentication, optimize database queries, and write clean, tested code.",
        "requirements": "Django, DRF, PostgreSQL, JWT, Python, Docker",
        "skills": ["Django", "Django REST Framework", "PostgreSQL", "JWT", "Python", "Docker", "Redis"],
        "salary_min": 95000, "salary_max": 135000, "experience_years": 3,
    },
    {
        "title": "Software Engineer - Python",
        "company": "Enterprise Solutions",
        "location": "Dallas, TX",
        "location_type": "onsite",
        "description": "Join our engineering team to build enterprise-grade software solutions. Strong Python skills required with experience in microservices architecture.",
        "requirements": "Python, Microservices, Docker, PostgreSQL, REST APIs",
        "skills": ["Python", "Microservices", "Docker", "PostgreSQL", "REST APIs", "Celery", "Redis"],
        "salary_min": 100000, "salary_max": 140000, "experience_years": 3,
    },
]


class Command(BaseCommand):
    help = 'Seed sample jobs into the database'

    def handle(self, *args, **kwargs):
        if Job.objects.exists():
            self.stdout.write(self.style.WARNING('Jobs already exist. Skipping seed.'))
            return
        for job_data in SAMPLE_JOBS:
            Job.objects.create(**job_data)
        self.stdout.write(self.style.SUCCESS(f'Successfully seeded {len(SAMPLE_JOBS)} jobs.'))
