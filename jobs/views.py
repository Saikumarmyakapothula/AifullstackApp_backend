from rest_framework import generics, filters, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend
from .models import Job
from .serializers import JobSerializer
from .services import fetch_external_jobs, rank_jobs_for_resume
from resumes.models import Resume


class JobListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = JobSerializer
    queryset = Job.objects.filter(is_active=True)
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['location_type', 'experience_years']
    search_fields = ['title', 'company', 'location', 'description']
    ordering_fields = ['created_at', 'salary_min']

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        if request.query_params.get('ranked') not in ('1', 'true', 'True'):
            return Response(self.get_serializer(queryset, many=True).data)

        resume = Resume.objects.filter(user=request.user, is_active=True).first()
        if not resume or not resume.extracted_text:
            return Response({'error': 'Upload an active resume before ranking jobs.'}, status=status.HTTP_400_BAD_REQUEST)

        limit = min(int(request.query_params.get('limit') or 50), 100)
        try:
            ranked = rank_jobs_for_resume(resume, list(queryset[:limit]))
        except ValueError as exc:
            return Response({'error': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        jobs = [job for job, _score in ranked]
        data = self.get_serializer(jobs, many=True).data
        score_by_id = {job.id: score for job, score in ranked}
        for item in data:
            item['resume_match_score'] = max(0, min(100, round(((score_by_id[item['id']] + 1) / 2) * 100)))
        return Response(data)


class JobDetailView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = JobSerializer
    queryset = Job.objects.filter(is_active=True)


class FetchExternalJobsView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        query = request.data.get('query', '').strip()
        location = request.data.get('location', '').strip()
        page = int(request.data.get('page') or 1)
        results_per_page = min(int(request.data.get('results_per_page') or 20), 50)

        providers = request.data.get('providers') or None
        if isinstance(providers, str):
            providers = [p.strip() for p in providers.split(',') if p.strip()]

        jobs, provider_counts, provider_errors = fetch_external_jobs(
            query=query,
            location=location,
            page=page,
            results_per_page=results_per_page,
            providers=providers,
        )

        return Response({
            'count': len(jobs),
            'provider_counts': provider_counts,
            'provider_errors': provider_errors,
            'jobs': JobSerializer(jobs, many=True).data,
        })
