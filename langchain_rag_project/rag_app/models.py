from django.db import models
from django.contrib.auth.models import User

# 知识库
class KnowledgeBase(models.Model):
    name = models.CharField(max_length=100, verbose_name="知识库名称")
    desc = models.TextField(blank=True, verbose_name="简介")
    create_time = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

# 上传文件
class UploadFile(models.Model):
    kb = models.ForeignKey(KnowledgeBase, on_delete=models.CASCADE, related_name="files")
    filename = models.CharField(max_length=200)
    file_path = models.CharField(max_length=500)
    file_type = models.CharField(max_length=20)
    upload_user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    upload_time = models.DateTimeField(auto_now_add=True)
    is_embedding = models.BooleanField(default=False, verbose_name="是否已向量化")

# 对话会话
class ChatSession(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    kb = models.ForeignKey(KnowledgeBase, on_delete=models.CASCADE)
    session_id = models.CharField(max_length=64, unique=True)
    create_time = models.DateTimeField(auto_now_add=True)

# 对话记录
class ChatHistory(models.Model):
    session = models.ForeignKey(ChatSession, on_delete=models.CASCADE, related_name="chat_list")
    question = models.TextField()
    answer = models.TextField()
    create_time = models.DateTimeField(auto_now_add=True)