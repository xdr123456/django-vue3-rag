"""
URL configuration for langchain_rag_project project.
"""
from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rag_app.views import (
    KnowledgeBaseViewSet,
    UploadFileViewSet,
    ChatSessionViewSet,
    FileUploadView,
    RAGChatView,
    rag_stream_chat
)

router = DefaultRouter(trailing_slash=False)
router.register(r'knowledgebases', KnowledgeBaseViewSet, basename='knowledgebase')
router.register(r'files', UploadFileViewSet, basename='file')
router.register(r'sessions', ChatSessionViewSet, basename='session')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),
    path('api/kb/upload', FileUploadView.as_view()),
    path('api/rag/chat', RAGChatView.as_view()),
    path('api/rag/stream', rag_stream_chat),
]
