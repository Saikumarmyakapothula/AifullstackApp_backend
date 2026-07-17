from django.db import models
from django.db.models import Q


class Job(models.Model):
    LOCATION_TYPE_CHOICES = [('remote', 'Remote'), ('onsite', 'On-site'), ('hybrid', 'Hybrid')]
    SOURCE_CHOICES = [
        ('internal', 'Internal'),
        ('arbeitnow', 'Arbeitnow'),
        ('remotive', 'Remotive'),
        ('greenhouse', 'Greenhouse'),
        ('lever', 'Lever'),
        ('adzuna', 'Adzuna'),
    ]

    title = models.CharField(max_length=200)
    company = models.CharField(max_length=200)
    location = models.CharField(max_length=200)
    location_type = models.CharField(max_length=20, choices=LOCATION_TYPE_CHOICES, default='onsite')
    description = models.TextField()
    requirements = models.TextField(blank=True)
    skills = models.JSONField(default=list)
    salary_min = models.IntegerField(null=True, blank=True)
    salary_max = models.IntegerField(null=True, blank=True)
    experience_years = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    source = models.CharField(max_length=50, choices=SOURCE_CHOICES, default='internal')
    external_id = models.CharField(max_length=255, blank=True, db_index=True)
    source_url = models.URLField(blank=True)
    apply_url = models.URLField(blank=True)
    is_external = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    fetched_at = models.DateTimeField(null=True, blank=True)
    embedding = models.JSONField(null=True, blank=True)
    embedding_model = models.CharField(max_length=100, blank=True)
    embedded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['source', 'external_id'],
                condition=~Q(external_id=''),
                name='unique_external_job_per_source',
            )
        ]

    def __str__(self):
        return f"{self.title} at {self.company}"
