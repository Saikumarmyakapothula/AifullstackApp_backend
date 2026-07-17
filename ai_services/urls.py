from django.urls import path
from .views import (
    ParseResumeView, AnalyzeResumeView, JobMatchView,
    GenerateCoverLetterView, MockInterviewGenerateView,
    EvaluateAnswerView, CareerChatView, DashboardStatsView
)

urlpatterns = [
    path('parse-resume/', ParseResumeView.as_view(), name='parse-resume'),
    path('analyze-resume/', AnalyzeResumeView.as_view(), name='analyze-resume'),
    path('job-match/', JobMatchView.as_view(), name='job-match'),
    path('generate-cover-letter/', GenerateCoverLetterView.as_view(), name='cover-letter'),
    path('mock-interview/', MockInterviewGenerateView.as_view(), name='mock-interview'),
    path('evaluate-answer/', EvaluateAnswerView.as_view(), name='evaluate-answer'),
    path('chat/', CareerChatView.as_view(), name='career-chat'),
    path('dashboard-stats/', DashboardStatsView.as_view(), name='dashboard-stats'),
]
