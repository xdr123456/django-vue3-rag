# 知识库智能体 (RAG Knowledge Base Agent)

基于 **Django + LangChain + RAG + Vue3** 的知识库智能问答系统，支持文档上传、向量化检索和流式对话。

## 技术栈

**后端：**
- Django 4.2 + Django REST Framework
- LangChain (LCEL 表达式语言)
- FAISS 向量数据库
- 阿里云通义千问 (OpenAI 兼容格式)

**前端：**
- Vue 3
- Ant Design Vue
- MarkdownIt (Markdown 渲染)

## 项目结构

```
langchain_rag_project/
├── langchain_rag_project/       # Django 项目配置
│   ├── settings.py              # 全局配置
│   ├── urls.py                  # URL 路由
│   ├── wsgi.py                  # WSGI 部署入口
│   └── asgi.py                  # ASGI 部署入口
├── rag_app/                     # 核心业务应用
│   ├── models.py                # 数据模型（4 张表）
│   ├── serializers.py           # DRF 序列化器
│   ├── views.py                 # API 视图层
│   ├── langchain_rag.py         # RAG 核心逻辑
│   ├── admin.py                 # Django 后台
│   ├── apps.py                  # 应用配置
│   └── migrations/              # 数据库迁移
├── vector_db/                   # FAISS 向量库存储目录
├── media/kb_files/              # 上传文件存储目录
├── db.sqlite3                   # SQLite 数据库
└── manage.py                    # Django 管理脚本

frontend/                        # 前端项目
├── src/
│   ├── views/Chat.vue           # 聊天页面
│   ├── api/index.js             # API 请求封装
│   └── ...
└── ...
```

## 核心功能

- **知识库管理**：创建、删除知识库
- **文档管理**：上传 PDF/DOCX/TXT 文件，自动向量化
- **智能问答**：基于 RAG 的知识库检索问答
- **流式对话**：SSE 流式输出，实时显示回答
- **多轮对话**：支持会话历史记忆，自动改写问题

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/knowledgebases` | 知识库列表 |
| POST | `/api/knowledgebases` | 创建知识库 |
| GET | `/api/knowledgebases/{id}` | 知识库详情 |
| DELETE | `/api/knowledgebases/{id}/delete_kb` | 删除知识库 |
| GET | `/api/files` | 文件列表（支持 kb_id 筛选） |
| DELETE | `/api/files/{id}/delete_file` | 删除文件 |
| POST | `/api/kb/upload` | 上传文件并向量化 |
| GET | `/api/sessions` | 会话列表（支持 kb_id 筛选） |
| POST | `/api/sessions` | 创建会话 |
| DELETE | `/api/sessions/{session_id}` | 删除会话 |
| GET | `/api/sessions/{session_id}/history` | 获取会话历史 |
| POST | `/api/rag/chat` | 普通问答 |
| GET | `/api/rag/stream` | 流式问答（SSE） |

## 快速开始

### 环境要求

- Python 3.10+
- Node.js 16+

### 后端启动

```bash
cd langchain_rag_project

# 安装依赖
pip install django djangorestframework django-cors-headers
pip install langchain langchain-openai langchain-core
pip install faiss-cpu numpy requests
pip install pypdf docx2txt

# 数据库迁移
python manage.py migrate

# 启动服务
python manage.py runserver
```

### 前端启动

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

### 配置说明

在 `langchain_rag_project/settings.py` 中配置以下参数：

```python
# 大模型配置
LLM_API_KEY = "your-api-key"
LLM_BASE_URL = "https://your-llm-endpoint/compatible-mode/v1"
LLM_MODEL_NAME = "qwen3.7-plus"

# Embedding 模型配置
EMBEDDING_MODEL_NAME = "text-embedding-v3"

# 向量库存储路径
VECTOR_STORE_PATH = "./vector_db"

# 上传文件存储路径
MEDIA_ROOT = "./media"
```

## RAG 流程

```
用户问题 + 历史记录
       ↓
 问题改写（LLM 生成独立问题）
       ↓
 向量检索（FAISS 相似度搜索）
       ↓
 基于上下文回答（LLM 生成回答）
       ↓
 流式输出（SSE 逐字返回前端）
```

## 数据模型

```
KnowledgeBase  1───*  UploadFile
       │
       1
       │
       *
ChatSession    1───*  ChatHistory
```

- **KnowledgeBase** — 知识库（名称、简介）
- **UploadFile** — 上传文件（关联知识库、文件路径、向量化状态）
- **ChatSession** — 对话会话（UUID 标识、关联知识库）
- **ChatHistory** — 对话记录（问题、回答、关联会话）
