from rest_framework import serializers
from .models import MockInterview, ChatHistory


class MockInterviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = MockInterview
        fields = '__all__'
        read_only_fields = ['id', 'user', 'created_at']


class ChatHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatHistory
        fields = ['id', 'role', 'content', 'created_at']
