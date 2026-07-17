from django.contrib import admin
from .models import Job

@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ['title', 'company', 'location', 'location_type', 'source', 'is_external', 'is_active', 'created_at']
    search_fields = ['title', 'company', 'external_id']
    list_filter = ['location_type', 'source', 'is_external', 'is_active']
