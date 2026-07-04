from rest_framework import serializers
from .models import KnowledgeBase, UploadFile, ChatSession, ChatHistory


class KnowledgeBaseSerializer(serializers.ModelSerializer):
    file_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = KnowledgeBase
        fields = ['id', 'name', 'desc', 'create_time', 'file_count']
        read_only_fields = ['id', 'create_time', 'file_count']


class UploadFileSerializer(serializers.ModelSerializer):
    kb_name = serializers.CharField(source='kb.name', read_only=True)

    class Meta:
        model = UploadFile
        fields = ['id', 'kb', 'kb_name', 'filename', 'file_type', 'upload_time', 'is_embedding']
        read_only_fields = ['id', 'upload_time', 'is_embedding', 'kb_name']


class ChatHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatHistory
        fields = ['id', 'question', 'answer', 'create_time']
        read_only_fields = ['id', 'create_time']


class ChatSessionSerializer(serializers.ModelSerializer):
    kb_name = serializers.CharField(source='kb.name', read_only=True)
    chat_list = ChatHistorySerializer(many=True, read_only=True)
    message_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = ChatSession
        fields = ['id', 'session_id', 'kb', 'kb_name', 'create_time', 'chat_list', 'message_count']
        read_only_fields = ['id', 'session_id', 'create_time', 'chat_list', 'kb_name', 'message_count']
