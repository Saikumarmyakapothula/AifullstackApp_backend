from rest_framework import serializers
from .models import Job


class JobSerializer(serializers.ModelSerializer):
    salary_range = serializers.SerializerMethodField()
    external_apply_url = serializers.SerializerMethodField()

    class Meta:
        model = Job
        fields = '__all__'

    def get_salary_range(self, obj):
        if obj.salary_min and obj.salary_max:
            return f"${obj.salary_min:,} - ${obj.salary_max:,}"
        return None

    def get_external_apply_url(self, obj):
        return obj.apply_url or obj.source_url
