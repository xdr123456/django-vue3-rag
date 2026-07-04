<template>
  <div class="chat-page">
    <a-layout class="chat-layout">
      <a-layout-sider width="280" class="session-sider">
        <div class="sider-header">
          <a-button
            type="primary"
            block
            @click="createNewSession"
          >
            <plus-outlined />
            新建对话
          </a-button>
        </div>
        <div class="sider-title">对话历史</div>
        <div class="session-list">
          <div
            v-for="session in sessionList"
            :key="session.id"
            class="session-item"
            :class="{ active: currentSessionId === session.session_id }"
            @click="switchSession(session.session_id)"
          >
            <div class="session-icon">
              <message-outlined />
            </div>
            <div class="session-info">
              <div class="session-name">{{ session.chat_list[0]?.question }}</div>
              <div class="session-meta">
                <span>{{ session.message_count || 0 }} 条消息</span>
              </div>
            </div>
            <a-button
              type="text"
              size="small"
              danger
              class="delete-btn"
              @click.stop="deleteSession(session.session_id)"
            >
              <delete-outlined />
            </a-button>
          </div>
          <a-empty v-if="sessionList.length === 0" description="暂无对话" />
        </div>
        <div class="sider-footer">
          <a-button type="text" block @click="goBack">
            <arrow-left-outlined />
            返回知识库
          </a-button>
        </div>
      </a-layout-sider>

      <a-layout class="chat-main">
        <a-layout-header class="chat-header">
          <div class="kb-info">
            <book-outlined />
            <span>{{ kbName || '知识库智能体' }}</span>
          </div>
          <div class="header-actions">
            <a-tag color="green">在线</a-tag>
          </div>
        </a-layout-header>

        <a-layout-content class="chat-content" ref="chatContentRef">
          <div v-if="messages.length === 0" class="welcome">
            <div class="welcome-icon">
              <robot-outlined />
            </div>
            <h2>欢迎使用知识库智能体</h2>
            <p>基于 RAG 技术，智能检索知识库内容并回答您的问题</p>
            <div class="suggestions">
              <a-tag
                v-for="(q, idx) in suggestions"
                :key="idx"
                class="suggestion-tag"
                @click="sendSuggestion(q)"
              >
                {{ q }}
              </a-tag>
            </div>
          </div>
          <div v-else class="message-list">
            <div
              v-for="(msg, idx) in messages"
              :key="idx"
              class="message-item"
              :class="msg.role"
            >
              <div class="avatar" v-if="msg.content">
                <user-outlined v-if="msg.role === 'user'" />
                <robot-outlined  v-else />
              </div>
              <!-- 最后一条消息的内容为空时，显示正在输入的动画 -->
              <div class="message-content" v-if="msg.content || msg.role === 'user'">
                <div class="message-bubble" v-html="renderMarkdown(msg.content)"></div>
              </div>
            </div>
            <div v-if="isStreaming" class="message-item assistant">
              <div class="avatar">
                <robot-outlined />
              </div>
              <div class="message-content">
                <div class="message-bubble streaming">
                  <span class="typing-dot"></span>
                  <span class="typing-dot"></span>
                  <span class="typing-dot"></span>
                </div>
              </div>
            </div>
          </div>
        </a-layout-content>

        <a-layout-footer class="chat-footer">
          <div class="input-area">
            <a-textarea
              v-model:value="inputText"
              placeholder="请输入您的问题，按 Enter 发送，Shift+Enter 换行"
              :rows="2"
              :disabled="isStreaming"
              @keydown="handleKeyDown"
            />
            <a-button
              type="primary"
              :loading="isStreaming"
              @click="sendMessage"
              :disabled="!inputText.trim()"
            >
              <send-outlined />
              发送
            </a-button>
          </div>
          <div class="input-tip">
            支持 PDF / DOCX / TXT 文档的智能检索问答
          </div>
        </a-layout-footer>
      </a-layout>
    </a-layout>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { message } from 'ant-design-vue'
import MarkdownIt from 'markdown-it'
import {
  PlusOutlined,
  MessageOutlined,
  DeleteOutlined,
  ArrowLeftOutlined,
  BookOutlined,
  UserOutlined,
  RobotOutlined,
  SendOutlined
} from '@ant-design/icons-vue'
import { sessionApi, chatApi, kbApi } from '@/api'

const route = useRoute()
const router = useRouter()
const kbId = route.params.kbId

const md = new MarkdownIt()

const kbName = ref('')
const sessionList = ref([])
const currentSessionId = ref('')
const messages = ref([])
const inputText = ref('')
const isStreaming = ref(false)
const chatContentRef = ref(null)
let eventSource = null

const suggestions = [
  '这个知识库包含什么内容？',
  '请简要介绍一下主要知识点',
  '帮我总结一下关键信息'
]

const fetchKbInfo = async () => {
  try {
    const res = await kbApi.detail(kbId)
    kbName.value = res.name
  } catch (e) {
    kbName.value = '知识库'
  }
}

const fetchSessionList = async () => {
  try {
    const res = await sessionApi.list(kbId)
    sessionList.value = res.results || res.data || res || []
  } catch (e) {
    console.error('获取会话列表失败')
  }
}

const createNewSession = async () => {
  try {
    const res = await sessionApi.create(kbId)
    const session = res.data
    currentSessionId.value = session.session_id
    messages.value = []
    fetchSessionList()
  } catch (e) {
    message.error('创建会话失败')
  }
}

const switchSession = async (sessionId) => {
  if (isStreaming.value) return
  currentSessionId.value = sessionId
  messages.value = []
  try {
    const res = await sessionApi.history(sessionId)
    const history = res.data || res.results || res || []
    messages.value = history.map(h => ({
      role: 'user',
      content: h.question
    })).flatMap((userMsg, idx) => [
      userMsg,
      { role: 'assistant', content: history[idx].answer }
    ])
    inputText.value = ''
  } catch (e) {
    message.error('加载历史消息失败')
  }
  scrollToBottom()
}

const deleteSession = async (sessionId) => {
  try {
    await sessionApi.delete(sessionId)
    message.success('删除成功')
    if (currentSessionId.value === sessionId) {
      currentSessionId.value = ''
      messages.value = []
    }
    fetchSessionList()
  } catch (e) {
    message.error('删除失败')
  }
}

const sendSuggestion = (text) => {
  inputText.value = text
  sendMessage()
}

const sendMessage = async () => {
  const text = inputText.value.trim()
  if (!text || isStreaming.value) return

  // 立即加锁，防止 await 期间重复触发
  isStreaming.value = true

  if (eventSource) {
    eventSource.close()
    eventSource = null
  }

  if (!currentSessionId.value) {
    try {
      const res = await sessionApi.create(kbId)
      currentSessionId.value = res.data.session_id
      fetchSessionList()
    } catch (e) {
      isStreaming.value = false
      message.error('创建会话失败')
      return
    }
  }

  messages.value.push({ role: 'user', content: text })
  inputText.value = ''

  await nextTick()
  scrollToBottom()

  const assistantMsg = { role: 'assistant', content: '' }
  messages.value.push(assistantMsg)

  try {
    eventSource = chatApi.streamChat(
      kbId,
      text,
      currentSessionId.value,
      (content) => {
        assistantMsg.content += content
        scrollToBottom()
      },
      () => {
        isStreaming.value = false
        eventSource = null
        fetchSessionList()
      },
      (error) => {
        isStreaming.value = false
        eventSource = null
        message.error(error || '对话出错')
      }
    )
  } catch (e) {
    isStreaming.value = false
    message.error('发送消息失败')
  }
}

const handleKeyDown = (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    sendMessage()
  }
}

const renderMarkdown = (content) => {
  if (!content) return ''
  return md.render(content)
}

const scrollToBottom = () => {
  nextTick(() => {
    if (chatContentRef.value) {
      chatContentRef.value.scrollTop = chatContentRef.value.scrollHeight
    }
  })
}

const goBack = () => {
  router.push('/knowledge')
}

onMounted(() => {
  fetchKbInfo()
  fetchSessionList()
})
</script>

<style scoped>
.chat-page {
  height: calc(100vh - 64px - 48px);
  margin: -24px;
}

.chat-layout {
  height: 100%;
}

.session-sider {
  background: #f7f8fa;
  border-right: 1px solid #e8e8e8;
  display: flex;
  flex-direction: column;
}

.sider-header {
  padding: 16px;
  border-bottom: 1px solid #e8e8e8;
}

.sider-title {
  padding: 12px 16px 8px;
  font-size: 13px;
  color: #8c8c8c;
  font-weight: 500;
}

.session-list {
  flex: 1;
  overflow-y: auto;
  padding: 0 8px;
  height: calc(100% - 210px);
}

.session-item {
  display: flex;
  align-items: center;
  padding: 10px 12px;
  border-radius: 6px;
  cursor: pointer;
  margin-bottom: 4px;
  transition: all 0.2s;
}

.session-item:hover {
  background: #e6f4ff;
}

.session-item.active {
  background: #e6f4ff;
  border: 1px solid #1677ff;
}

.session-icon {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  background: #1677ff;
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 10px;
  flex-shrink: 0;
}

.session-info {
  flex: 1;
  min-width: 0;
}

.session-name {
  font-size: 14px;
  color: #262626;
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.session-meta {
  font-size: 12px;
  color: #8c8c8c;
  margin-top: 2px;
}

.delete-btn {
  opacity: 0;
  transition: opacity 0.2s;
}

.session-item:hover .delete-btn {
  opacity: 1;
}

.sider-footer {
  padding: 12px;
  border-top: 1px solid #e8e8e8;
}

.chat-main {
  display: flex;
  flex-direction: column;
  background: white;
}

.chat-header {
  background: white;
  border-bottom: 1px solid #e8e8e8;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 24px;
  height: 60px;
  line-height: 60px;
}

.kb-info {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 600;
  color: #262626;
}

.chat-content {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
  background: #fafafa;
}

.welcome {
  text-align: center;
  padding: 60px 20px;
}

.welcome-icon {
  font-size: 64px;
  color: #1677ff;
  margin-bottom: 20px;
}

.welcome h2 {
  margin: 0 0 12px;
  color: #262626;
}

.welcome p {
  color: #8c8c8c;
  margin: 0 0 24px;
}

.suggestions {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  justify-content: center;
}

.suggestion-tag {
  cursor: pointer;
  font-size: 14px;
  padding: 6px 14px;
}

.suggestion-tag:hover {
  background: #e6f4ff;
}

.message-list {
  max-width: 900px;
  margin: 0 auto;
}

.message-item {
  display: flex;
  margin-bottom: 20px;
  gap: 12px;
}

.message-item.user {
  flex-direction: row-reverse;
}

.avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  font-size: 18px;
}

.message-item.user .avatar {
  background: #1677ff;
  color: white;
}

.message-item.assistant .avatar {
  background: #52c41a;
  color: white;
}

.message-content {
  max-width: calc(100% - 60px);
}

.message-bubble {
  padding: 12px 16px;
  border-radius: 12px;
  line-height: 1.6;
  word-break: break-word;
}

.message-item.user .message-bubble {
  background: #1677ff;
  color: white;
  border-top-right-radius: 4px;
}

.message-item.assistant .message-bubble {
  background: white;
  color: #262626;
  border: 1px solid #e8e8e8;
  border-top-left-radius: 4px;
}

.message-bubble :deep(p) {
  margin: 0 0 8px;
}

.message-bubble :deep(p:last-child) {
  margin-bottom: 0;
}

.message-bubble :deep(ul),
.message-bubble :deep(ol) {
  margin: 8px 0;
  padding-left: 24px;
}

.message-bubble :deep(code) {
  background: rgba(0, 0, 0, 0.06);
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 13px;
}

.message-item.user .message-bubble :deep(code) {
  background: rgba(255, 255, 255, 0.2);
}

.message-bubble :deep(pre) {
  background: #f6f8fa;
  padding: 12px;
  border-radius: 6px;
  overflow-x: auto;
}

.streaming {
  display: flex;
  align-items: center;
  padding: 16px;
}

.typing-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #bfbfbf;
  margin: 0 3px;
  animation: typing 1.4s infinite;
}

.typing-dot:nth-child(2) {
  animation-delay: 0.2s;
}

.typing-dot:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes typing {
  0%, 60%, 100% {
    transform: translateY(0);
    opacity: 0.5;
  }
  30% {
    transform: translateY(-6px);
    opacity: 1;
  }
}

.chat-footer {
  background: white;
  border-top: 1px solid #e8e8e8;
  padding: 16px 24px;
}

.input-area {
  display: flex;
  gap: 12px;
  align-items: flex-end;
}

.input-area :deep(.ant-input-affix-wrapper) {
  flex: 1;
}

.input-tip {
  text-align: center;
  font-size: 12px;
  color: #bfbfbf;
  margin-top: 8px;
}
</style>
