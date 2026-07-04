import os
import json
import requests
from django.conf import settings
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate, ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from langchain_core.embeddings import Embeddings
from langchain_core.documents import Document
import faiss
import numpy as np

llm = ChatOpenAI(
    api_key=settings.LLM_API_KEY,
    base_url=settings.LLM_BASE_URL,
    model_name=settings.LLM_MODEL_NAME,
    temperature=0.3,
    streaming=True
)


class AliyunEmbeddings(Embeddings):
    """阿里云通义千问Embedding，兼容OpenAI格式，用requests直接调用"""

    def __init__(self, api_key, base_url, model):
        self.api_key = api_key
        self.base_url = base_url.rstrip('/')
        self.model = model
        self._url = f"{self.base_url}/embeddings"

    def _embed(self, texts):
        if isinstance(texts, str):
            texts = [texts]
        resp = requests.post(
            self._url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            },
            json={"model": self.model, "input": texts},
            timeout=30
        )
        resp.raise_for_status()
        data = resp.json()
        return [item["embedding"] for item in data["data"]]

    def embed_documents(self, texts):
        results = []
        for i in range(0, len(texts), 25):
            batch = texts[i:i + 25]
            results.extend(self._embed(batch))
        return results

    def embed_query(self, text):
        return self._embed(text)[0]


embeddings = AliyunEmbeddings(
    api_key=settings.LLM_API_KEY,
    base_url=settings.LLM_BASE_URL,
    model=settings.EMBEDDING_MODEL_NAME
)


# ========== 文件加载 ==========

def load_document(file_path, file_type):
    """加载文档，返回 Document 列表"""
    docs = []
    if file_type == "pdf":
        import pypdf
        reader = pypdf.PdfReader(file_path)
        text = "\n\n".join(page.extract_text() or "" for page in reader.pages)
        docs.append(Document(page_content=text, metadata={"source": file_path}))
    elif file_type == "docx":
        import docx2txt
        text = docx2txt.process(file_path)
        docs.append(Document(page_content=text, metadata={"source": file_path}))
    elif file_type == "txt":
        with open(file_path, "r", encoding="utf-8") as f:
            docs.append(Document(page_content=f.read(), metadata={"source": file_path}))
    return docs


# ========== 文本分割 ==========

def split_documents(docs, chunk_size=600, chunk_overlap=100):
    """递归字符分割，不依赖 langchain_text_splitters"""
    separators = ["\n\n", "\n", "。", "！", "？", ".", "!", "?", " ", ""]
    result = []
    for doc in docs:
        text = doc.page_content
        if len(text) <= chunk_size:
            result.append(doc)
            continue
        chunks = _recursive_split(text, separators, chunk_size, chunk_overlap)
        for i, chunk in enumerate(chunks):
            result.append(Document(page_content=chunk, metadata={**doc.metadata, "chunk": i}))
    return result


def _recursive_split(text, separators, chunk_size, chunk_overlap):
    if len(text) <= chunk_size:
        return [text]
    for sep in separators:
        if sep and sep in text:
            parts = text.split(sep)
            chunks = []
            current = ""
            for part in parts:
                candidate = current + sep + part if current else part
                if len(candidate) > chunk_size and current:
                    chunks.append(current)
                    overlap = current[-chunk_overlap:] if chunk_overlap > 0 else ""
                    current = overlap + sep + part if overlap else part
                else:
                    current = candidate
            if current:
                chunks.append(current)
            return chunks
    return [text[i:i + chunk_size] for i in range(0, len(text), chunk_size - chunk_overlap)]


# ========== 向量存储（基于 FAISS） ==========

class SimpleFAISSStore:
    """简化的FAISS向量存储，不依赖 langchain_community"""

    def __init__(self, embedding_function):
        self.embedding_function = embedding_function
        self.index = None
        self.documents = []
        self.metadatas = []

    def add_documents(self, docs):
        texts = [d.page_content for d in docs]
        vectors = self.embedding_function.embed_documents(texts)
        vectors = np.array(vectors, dtype=np.float32)
        if self.index is None:
            self.index = faiss.IndexFlatL2(vectors.shape[1])
        self.index.add(vectors)
        self.documents.extend(docs)

    def similarity_search(self, query, k=4):
        if self.index is None or not self.documents:
            return []
        query_vec = np.array([self.embedding_function.embed_query(query)], dtype=np.float32)
        k = min(k, len(self.documents))
        _, indices = self.index.search(query_vec, k)
        return [self.documents[i] for i in indices[0] if i < len(self.documents)]

    def save(self, path):
        os.makedirs(path, exist_ok=True)
        faiss.write_index(self.index, os.path.join(path, "index.faiss"))
        docs_data = [{"page_content": d.page_content, "metadata": d.metadata} for d in self.documents]
        with open(os.path.join(path, "docs.json"), "w", encoding="utf-8") as f:
            json.dump(docs_data, f, ensure_ascii=False)

    @classmethod
    def load(cls, path, embedding_function):
        store = cls(embedding_function)
        store.index = faiss.read_index(os.path.join(path, "index.faiss"))
        with open(os.path.join(path, "docs.json"), "r", encoding="utf-8") as f:
            docs_data = json.load(f)
        store.documents = [Document(page_content=d["page_content"], metadata=d["metadata"]) for d in docs_data]
        return store

    def as_retriever(self, search_kwargs=None):
        search_kwargs = search_kwargs or {}
        k = search_kwargs.get("k", 4)

        class Retriever:
            def invoke(self, query):
                return store.similarity_search(query, k=k)
            def get_relevant_documents(self, query):
                return store.similarity_search(query, k=k)

        store = self
        return Retriever()


def build_vector_store(kb_id, split_docs):
    save_path = os.path.join(settings.VECTOR_STORE_PATH, f"kb_{kb_id}")
    if os.path.exists(os.path.join(save_path, "index.faiss")):
        db = SimpleFAISSStore.load(save_path, embeddings)
        db.add_documents(split_docs)
    else:
        db = SimpleFAISSStore(embeddings)
        db.add_documents(split_docs)
    db.save(save_path)
    return db


def get_vector_store(kb_id):
    save_path = os.path.join(settings.VECTOR_STORE_PATH, f"kb_{kb_id}")
    if not os.path.exists(os.path.join(save_path, "index.faiss")):
        return None
    return SimpleFAISSStore.load(save_path, embeddings)


# ========== RAG 链 ==========

RAG_PROMPT_TEMPLATE = """
你是专业知识库问答助手，请严格依据下面参考内容回答用户问题。
如果参考内容没有相关信息，直接告知不知道，不要编造答案。

参考内容：
{context}

用户问题：{question}
"""
rag_prompt = PromptTemplate(
    template=RAG_PROMPT_TEMPLATE,
    input_variables=["context", "question"]
)

CONTEXTUALIZE_Q_SYSTEM_PROMPT = """
根据聊天历史和最新的用户问题，将用户问题改写为一个独立的、不需要聊天历史也能理解的独立问题。
不要回答问题，只需要重新表述问题，如果需要的话。
"""

QA_SYSTEM_PROMPT = """
你是专业的知识库智能助手，请严格依据下面的参考内容回答用户问题。
如果参考内容中没有相关信息，请直接说"抱歉，我在知识库中没有找到相关信息。"，不要编造答案。
回答要准确、清晰、有条理。

参考内容：
{context}
"""


def format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)


def get_rag_chain(kb_id):
    db = get_vector_store(kb_id)
    if not db:
        return None
    retriever = db.as_retriever(search_kwargs={"k": 3})

    rag_chain = (
        {"context": retriever | format_docs, "question": RunnablePassthrough()}
        | rag_prompt
        | llm
        | StrOutputParser()
    )

    class RAGChainWrapper:
        def __init__(self, chain, retriever):
            self.chain = chain
            self.retriever = retriever

        def invoke(self, inputs):
            query = inputs.get("query", "")
            docs = self.retriever.invoke(query)
            result = self.chain.invoke(query)
            return {"result": result, "source_documents": docs}

        def stream(self, inputs):
            query = inputs.get("query", "")
            for chunk in self.chain.stream(query):
                yield {"result": chunk}

    return RAGChainWrapper(rag_chain, retriever)


def get_conversational_rag_chain(kb_id):
    db = get_vector_store(kb_id)
    if not db:
        return None
    retriever = db.as_retriever(search_kwargs={"k": 4})

    contextualize_q_prompt = ChatPromptTemplate.from_messages([
        ("system", CONTEXTUALIZE_Q_SYSTEM_PROMPT),
        MessagesPlaceholder("chat_history"),
        ("human", "{input}"),
    ])

    qa_prompt = ChatPromptTemplate.from_messages([
        ("system", QA_SYSTEM_PROMPT),
        MessagesPlaceholder("chat_history"),
        ("human", "{input}"),
    ])

    def contextualized_question(inputs):
        chat_history = inputs.get("chat_history", [])
        if not chat_history:
            return inputs["input"]
        chain = contextualize_q_prompt | llm | StrOutputParser()
        return chain.invoke(inputs)

    def retrieve_and_format(inputs):
        question = inputs["standalone_question"]
        docs = retriever.invoke(question)
        return {"docs": docs, "context": format_docs(docs)}

    class ConversationalRAGChain:
        def invoke(self, inputs):
            chat_history = inputs.get("chat_history", [])
            input_question = inputs.get("input", "")

            standalone_q = contextualized_question({
                "input": input_question,
                "chat_history": chat_history
            })

            retrieval_result = retrieve_and_format({"standalone_question": standalone_q})
            context = retrieval_result["context"]
            source_docs = retrieval_result["docs"]

            qa_inputs = {
                "context": context,
                "chat_history": chat_history,
                "input": input_question
            }
            qa_chain = qa_prompt | llm | StrOutputParser()
            answer = qa_chain.invoke(qa_inputs)

            return {
                "answer": answer,
                "context": context,
                "input": input_question,
                "source_documents": source_docs
            }

        def stream(self, inputs):
            chat_history = inputs.get("chat_history", [])
            input_question = inputs.get("input", "")

            standalone_q = contextualized_question({
                "input": input_question,
                "chat_history": chat_history
            })

            retrieval_result = retrieve_and_format({"standalone_question": standalone_q})
            context = retrieval_result["context"]

            qa_inputs = {
                "context": context,
                "chat_history": chat_history,
                "input": input_question
            }
            qa_chain = qa_prompt | llm | StrOutputParser()

            for chunk in qa_chain.stream(qa_inputs):
                yield {"answer": chunk}

    return ConversationalRAGChain()


def format_chat_history(history_list):
    chat_history = []
    for msg in history_list:
        chat_history.append(HumanMessage(content=msg["question"]))
        chat_history.append(AIMessage(content=msg["answer"]))
    return chat_history
