from django.urls import path
from .views import JobListView, JobDetailView, FetchExternalJobsView

urlpatterns = [
    path('', JobListView.as_view(), name='job-list'),
    path('fetch/', FetchExternalJobsView.as_view(), name='job-fetch-external'),
    path('<int:pk>/', JobDetailView.as_view(), name='job-detail'),
]
