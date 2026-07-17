from django.urls import path
from .views import MockInterviewListCreateView, MockInterviewDetailView, ChatHistoryView

urlpatterns = [
    path('', MockInterviewListCreateView.as_view(), name='interview-list'),
    path('<int:pk>/', MockInterviewDetailView.as_view(), name='interview-detail'),
    path('chat/history/', ChatHistoryView.as_view(), name='chat-history'),
]
