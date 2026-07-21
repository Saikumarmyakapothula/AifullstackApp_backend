from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenRefreshView


class ApiRootView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        return Response({
            'status': 'ok',
            'message': 'AI Fullstack App backend is live.',
            'available_routes': [
                '/api/users/',
                '/api/resumes/',
                '/api/jobs/',
                '/api/applications/',
                '/api/interviews/',
                '/api/ai/',
                '/api/token/refresh/',
            ],
        })


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', ApiRootView.as_view()),
    path('api/users/', include('users.urls')),
    path('api/resumes/', include('resumes.urls')),
    path('api/jobs/', include('jobs.urls')),
    path('api/applications/', include('applications.urls')),
    path('api/interviews/', include('interviews.urls')),
    path('api/ai/', include('ai_services.urls')),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
