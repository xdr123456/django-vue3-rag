import axios from 'axios'

const request = axios.create({
  baseURL: '/api',
  timeout: 60000
})

request.interceptors.response.use(
  response => response.data,
  error => {
    console.error('请求错误:', error)
    return Promise.reject(error)
  }
)

export const kbApi = {
  list: () => request.get('/knowledgebases'),
  create: (data) => request.post('/knowledgebases', data),
  detail: (id) => request.get(`/knowledgebases/${id}`),
  delete: (id) => request.delete(`/knowledgebases/${id}/delete_kb`)
}

export const fileApi = {
  list: (kbId) => request.get('/files', { params: { kb_id: kbId } }),
  upload: (kbId, file) => {
    const formData = new FormData()
    formData.append('kb_id', kbId)
    formData.append('file', file)
    return request.post('/kb/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },
  delete: (id) => request.delete(`/files/${id}/delete_file`)
}

export const sessionApi = {
  list: (kbId) => request.get('/sessions', { params: { kb_id: kbId } }),
  create: (kbId) => request.post('/sessions', { kb_id: kbId }),
  delete: (id) => request.delete(`/sessions/${id}`),
  history: (id) => request.get(`/sessions/${id}/history`)
}

export const chatApi = {
  chat: (kbId, question, sessionId) => request.post('/rag/chat', {
    kb_id: kbId,
    question,
    session_id: sessionId
  }),
  streamChat: (kbId, question, sessionId, onMessage, onDone, onError) => {
    const params = new URLSearchParams({
      kb_id: kbId,
      question
    })
    if (sessionId) {
      params.append('session_id', sessionId)
    }
    const url = `/api/rag/stream?${params.toString()}`
    const eventSource = new EventSource(url)

    eventSource.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        if (data.type === 'content') {
          onMessage && onMessage(data.content)
        } else if (data.type === 'done') {
          onDone && onDone()
          eventSource.close()
        } else if (data.type === 'error') {
          onError && onError(data.content)
          eventSource.close()
        }
      } catch (e) {
        onMessage && onMessage(event.data)
      }
    }

    eventSource.onerror = (error) => {
      onError && onError('连接出错')
      eventSource.close()
    }

    return eventSource
  }
}

export default request
