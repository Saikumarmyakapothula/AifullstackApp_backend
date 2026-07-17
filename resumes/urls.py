from django.urls import path
from .views import ResumeListCreateView, ResumeDetailView, ActiveResumeView

urlpatterns = [
    path('', ResumeListCreateView.as_view(), name='resume-list'),
    path('active/', ActiveResumeView.as_view(), name='resume-active'),
    path('<int:pk>/', ResumeDetailView.as_view(), name='resume-detail'),
]
