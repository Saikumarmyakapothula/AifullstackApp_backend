from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import MockInterview, ChatHistory
from .serializers import MockInterviewSerializer, ChatHistorySerializer


class MockInterviewListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = MockInterviewSerializer

    def get_queryset(self):
        return MockInterview.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class MockInterviewDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = MockInterviewSerializer

    def get_queryset(self):
        return MockInterview.objects.filter(user=self.request.user)


class ChatHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        chats = ChatHistory.objects.filter(user=request.user).order_by('created_at')[:50]
        return Response(ChatHistorySerializer(chats, many=True).data)

    def delete(self, request):
        ChatHistory.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
