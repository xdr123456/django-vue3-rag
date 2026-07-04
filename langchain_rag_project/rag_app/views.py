import os
import uuid
import json
from django.http import JsonResponse, StreamingHttpResponse
from django.conf import settings
from django.db.models import Count
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import KnowledgeBase, UploadFile, ChatSession, ChatHistory
from .serializers import (
    KnowledgeBaseSerializer,
    UploadFileSerializer,
    ChatSessionSerializer,
    ChatHistorySerializer
)
from .langchain_rag import (
    load_document,
    split_documents,
    build_vector_store,
    get_conversational_rag_chain,
    format_chat_history
)


class KnowledgeBaseViewSet(viewsets.ModelViewSet):
    queryset = KnowledgeBase.objects.all().order_by('-create_time')
    serializer_class = KnowledgeBaseSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        queryset = queryset.annotate(file_count=Count('files'))
        return queryset

    @action(detail=True, methods=['delete'])
    def delete_kb(self, request, pk=None):
        kb = self.get_object()
        save_path = os.path.join(settings.VECTOR_STORE_PATH, f"kb_{kb.id}")
        if os.path.exists(save_path):
            import shutil
            shutil.rmtree(save_path)
        kb.delete()
        return Response({"code": 200, "msg": "删除成功"})


class UploadFileViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = UploadFile.objects.all().order_by('-upload_time')
    serializer_class = UploadFileSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        kb_id = self.request.query_params.get('kb_id')
        if kb_id:
            queryset = queryset.filter(kb_id=kb_id)
        return queryset

    @action(detail=True, methods=['delete'])
    def delete_file(self, request, pk=None):
        file_obj = self.get_object()
        if os.path.exists(file_obj.file_path):
            os.remove(file_obj.file_path)
        file_obj.delete()
        return Response({"code": 200, "msg": "删除成功"})


class FileUploadView(APIView):
    def post(self, request):
        kb_id = request.data.get("kb_id")
        file = request.FILES.get("file")
        if not all([kb_id, file]):
            return JsonResponse({"code": 400, "msg": "参数缺失"})

        suffix = file.name.split(".")[-1].lower()
        allow_suffix = ["pdf", "docx", "txt"]
        if suffix not in allow_suffix:
            return JsonResponse({"code": 400, "msg": "仅支持pdf/docx/txt"})

        save_dir = os.path.join(settings.MEDIA_ROOT, "kb_files")
        os.makedirs(save_dir, exist_ok=True)
        save_name = f"{uuid.uuid4()}.{suffix}"
        full_path = os.path.join(save_dir, save_name)

        with open(full_path, "wb") as f:
            f.write(file.read())

        file_obj = UploadFile.objects.create(
            kb_id=kb_id,
            filename=file.name,
            file_path=full_path,
            file_type=suffix,
        )

        try:
            docs = load_document(full_path, suffix)
            split_docs = split_documents(docs)
            build_vector_store(kb_id, split_docs)
            file_obj.is_embedding = True
            file_obj.save()
            return JsonResponse({"code": 200, "msg": "上传并向量化完成"})
        except Exception as e:
            return JsonResponse({"code": 500, "msg": f"向量化失败: {str(e)}"})


class ChatSessionViewSet(viewsets.ModelViewSet):
    queryset = ChatSession.objects.all().order_by('-create_time')
    serializer_class = ChatSessionSerializer
    lookup_field = 'session_id'

    def get_queryset(self):
        queryset = super().get_queryset()
        kb_id = self.request.query_params.get('kb_id')
        if kb_id:
            queryset = queryset.filter(kb_id=kb_id)
        queryset = queryset.annotate(message_count=Count('chat_list'))
        return queryset

    def create(self, request, *args, **kwargs):
        kb_id = request.data.get("kb_id")
        if not kb_id:
            return Response({"code": 400, "msg": "kb_id必填"}, status=400)
        session_id = uuid.uuid4().hex
        try:
            session = ChatSession.objects.create(
                kb_id=kb_id,
                session_id=session_id,
            )
            serializer = self.get_serializer(session)
            return Response({"code": 200, "data": serializer.data})
        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response({"code": 500, "msg": str(e)}, status=500)

    @action(detail=True, methods=['get'])
    def history(self, request, session_id=None):
        session = self.get_object()
        chat_list = session.chat_list.all().order_by('create_time')
        serializer = ChatHistorySerializer(chat_list, many=True)
        return Response({"code": 200, "data": serializer.data})


class RAGChatView(APIView):
    def post(self, request):
        kb_id = request.data.get("kb_id")
        question = request.data.get("question")
        session_id = request.data.get("session_id")
        if not kb_id or not question:
            return JsonResponse({"code": 400, "msg": "参数不全"})
        try:
            chain = get_conversational_rag_chain(kb_id)
            if not chain:
                return JsonResponse({"code": 400, "msg": "知识库不存在或未初始化"})

            history_list = []
            if session_id:
                try:
                    session = ChatSession.objects.get(session_id=session_id)
                    chat_list = session.chat_list.all().order_by('create_time')[:10]
                    history_list = [
                        {"question": c.question, "answer": c.answer}
                        for c in chat_list
                    ]
                except ChatSession.DoesNotExist:
                    pass

            chat_history = format_chat_history(history_list)
            result = chain.invoke({
                "input": question,
                "chat_history": chat_history
            })
            answer = result.get("answer", "")

            if session_id:
                try:
                    session = ChatSession.objects.get(session_id=session_id)
                    ChatHistory.objects.create(
                        session=session,
                        question=question,
                        answer=answer
                    )
                except ChatSession.DoesNotExist:
                    pass

            return JsonResponse({"code": 200, "answer": answer})
        except Exception as e:
            return JsonResponse({"code": 500, "msg": str(e)})


def rag_stream_chat(request):
    kb_id = request.GET.get("kb_id")
    question = request.GET.get("question")
    session_id = request.GET.get("session_id")

    try:
        chain = get_conversational_rag_chain(kb_id)
    except Exception as e:
        def error_gen():
            yield f"data: {json.dumps({'type': 'error', 'content': f'初始化失败: {str(e)}'}, ensure_ascii=False)}\n\n"
        return StreamingHttpResponse(error_gen(), content_type="text/event-stream")

    if not chain:
        def error_gen():
            yield f"data: {json.dumps({'type': 'error', 'content': '知识库不存在或尚未上传文件，请先上传文档'}, ensure_ascii=False)}\n\n"
        return StreamingHttpResponse(error_gen(), content_type="text/event-stream")

    history_list = []
    if session_id:
        try:
            session = ChatSession.objects.get(session_id=session_id)
            chat_list = session.chat_list.all().order_by('create_time')[:10]
            history_list = [
                {"question": c.question, "answer": c.answer}
                for c in chat_list
            ]
        except ChatSession.DoesNotExist:
            pass

    chat_history = format_chat_history(history_list)
    full_answer = []

    def stream_gen():
        nonlocal full_answer
        try:
            for chunk in chain.stream({
                "input": question,
                "chat_history": chat_history
            }):
                if "answer" in chunk:
                    content = chunk["answer"]
                    if content:
                        full_answer.append(content)
                        yield f"data: {json.dumps({'type': 'content', 'content': content}, ensure_ascii=False)}\n\n"
            if session_id:
                try:
                    session = ChatSession.objects.get(session_id=session_id)
                    ChatHistory.objects.create(
                        session=session,
                        question=question,
                        answer="".join(full_answer)
                    )
                except ChatSession.DoesNotExist:
                    pass
            yield f"data: {json.dumps({'type': 'done'}, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'content': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingHttpResponse(stream_gen(), content_type="text/event-stream")
