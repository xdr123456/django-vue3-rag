<template>
  <div class="knowledge-detail">
    <div class="page-header">
      <div>
        <a-button type="text" @click="goBack">
          <arrow-left-outlined />
          返回
        </a-button>
        <h2 style="display: inline; margin-left: 10px">{{ kbInfo?.name || '知识库详情' }}</h2>
      </div>
      <a-space>
        <a-upload
          :show-upload-list="false"
          :before-upload="handleBeforeUpload"
          :custom-request="handleUpload"
          accept=".pdf,.docx,.txt"
        >
          <a-button type="primary" :loading="uploading">
            <upload-outlined />
            上传文件
          </a-button>
        </a-upload>
        <a-button type="primary" ghost @click="goToChat">
          <message-outlined />
          开始对话
        </a-button>
      </a-space>
    </div>

    <a-descriptions bordered size="small" style="margin-bottom: 20px">
      <a-descriptions-item label="知识库名称">{{ kbInfo?.name }}</a-descriptions-item>
      <a-descriptions-item label="文件数量">{{ fileList.length }}</a-descriptions-item>
      <a-descriptions-item label="简介" :span="2">{{ kbInfo?.desc || '-' }}</a-descriptions-item>
    </a-descriptions>

    <h3>文件列表</h3>
    <a-table
      :columns="columns"
      :data-source="fileList"
      :loading="loading"
      :pagination="false"
      row-key="id"
    >
      <template #bodyCell="{ column, record }">
        <template v-if="column.key === 'file_type'">
          <a-tag :color="getTypeColor(record.file_type)">
            {{ record.file_type?.toUpperCase() }}
          </a-tag>
        </template>
        <template v-if="column.key === 'is_embedding'">
          <a-tag :color="record.is_embedding ? 'green' : 'orange'">
            {{ record.is_embedding ? '已向量化' : '处理中' }}
          </a-tag>
        </template>
        <template v-if="column.key === 'upload_time'">
          {{ formatDate(record.upload_time) }}
        </template>
        <template v-if="column.key === 'action'">
          <a-popconfirm
            title="确定删除该文件吗？"
            ok-text="确定"
            cancel-text="取消"
            @confirm="handleDelete(record.id)"
          >
            <a-button type="link" danger>
              <delete-outlined /> 删除
            </a-button>
          </a-popconfirm>
        </template>
      </template>
    </a-table>

    <a-empty v-if="!loading && fileList.length === 0" description="暂无文件，点击上方上传按钮添加" />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { message } from 'ant-design-vue'
import {
  ArrowLeftOutlined,
  UploadOutlined,
  MessageOutlined,
  DeleteOutlined
} from '@ant-design/icons-vue'
import { kbApi, fileApi } from '@/api'

const route = useRoute()
const router = useRouter()
const kbId = route.params.id

const loading = ref(false)
const uploading = ref(false)
const kbInfo = ref(null)
const fileList = ref([])

const columns = [
  { title: 'ID', dataIndex: 'id', key: 'id', width: 80 },
  { title: '文件名', dataIndex: 'filename', key: 'filename' },
  { title: '类型', dataIndex: 'file_type', key: 'file_type', width: 100 },
  { title: '状态', dataIndex: 'is_embedding', key: 'is_embedding', width: 120 },
  { title: '上传时间', dataIndex: 'upload_time', key: 'upload_time', width: 180 },
  { title: '操作', key: 'action', width: 100 }
]

const fetchKbInfo = async () => {
  try {
    const res = await kbApi.detail(kbId)
    kbInfo.value = res
  } catch (e) {
    message.error('获取知识库信息失败')
  }
}

const fetchFiles = async () => {
  loading.value = true
  try {
    const res = await fileApi.list(kbId)
    fileList.value = res.results || res.data || res || []
  } catch (e) {
    message.error('获取文件列表失败')
  } finally {
    loading.value = false
  }
}

const handleBeforeUpload = (file) => {
  const allowed = ['pdf', 'docx', 'txt']
  const suffix = file.name.split('.').pop().toLowerCase()
  if (!allowed.includes(suffix)) {
    message.error('仅支持 PDF、DOCX、TXT 格式')
    return false
  }
  return true
}

const handleUpload = async ({ file }) => {
  uploading.value = true
  try {
    const res = await fileApi.upload(kbId, file)
    if (res.code === 200) {
      message.success('上传成功')
      fetchFiles()
    } else {
      message.error(res.msg || '上传失败')
    }
  } catch (e) {
    message.error('上传失败')
  } finally {
    uploading.value = false
  }
}

const handleDelete = async (id) => {
  try {
    await fileApi.delete(id)
    message.success('删除成功')
    fetchFiles()
  } catch (e) {
    message.error('删除失败')
  }
}

const getTypeColor = (type) => {
  const colors = {
    pdf: 'red',
    docx: 'blue',
    txt: 'green'
  }
  return colors[type] || 'default'
}

const goBack = () => {
  router.push('/knowledge')
}

const goToChat = () => {
  router.push(`/chat/${kbId}`)
}

const formatDate = (dateStr) => {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('zh-CN')
}

onMounted(() => {
  fetchKbInfo()
  fetchFiles()
})
</script>

<style scoped>
.knowledge-detail {
  height: 100%;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.page-header h2 {
  margin: 0;
}
</style>
