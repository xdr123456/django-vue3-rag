<template>
  <div class="knowledge-base">
    <div class="page-header">
      <h2>知识库列表</h2>
      <a-button type="primary" @click="showCreateModal = true">
        <plus-outlined />
        新建知识库
      </a-button>
    </div>

    <a-table
      :columns="columns"
      :data-source="kbList"
      :loading="loading"
      :pagination="false"
      row-key="id"
    >
      <template #bodyCell="{ column, record }">
        <template v-if="column.key === 'action'">
          <a-space>
            <a-button type="link" @click="goToDetail(record.id)">
              <file-outlined /> 管理
            </a-button>
            <a-button type="link" @click="goToChat(record.id)">
              <message-outlined /> 对话
            </a-button>
            <a-popconfirm
              title="确定删除该知识库吗？"
              ok-text="确定"
              cancel-text="取消"
              @confirm="handleDelete(record.id)"
            >
              <a-button type="link" danger>
                <delete-outlined /> 删除
              </a-button>
            </a-popconfirm>
          </a-space>
        </template>
        <template v-if="column.key === 'file_count'">
          <a-tag color="blue">{{ record.file_count || 0 }} 个文件</a-tag>
        </template>
        <template v-if="column.key === 'create_time'">
          {{ formatDate(record.create_time) }}
        </template>
      </template>
    </a-table>

    <a-empty v-if="!loading && kbList.length === 0" description="暂无知识库，点击右上角创建" />

    <a-modal
      v-model:open="showCreateModal"
      title="新建知识库"
      @ok="handleCreate"
      ok-text="创建"
      cancel-text="取消"
      :confirm-loading="creating"
    >
      <a-form :model="formData" layout="vertical">
        <a-form-item label="知识库名称" required>
          <a-input v-model:value="formData.name" placeholder="请输入知识库名称" />
        </a-form-item>
        <a-form-item label="简介">
          <a-textarea
            v-model:value="formData.desc"
            placeholder="请输入知识库简介"
            :rows="3"
          />
        </a-form-item>
      </a-form>
    </a-modal>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { message } from 'ant-design-vue'
import {
  PlusOutlined,
  FileOutlined,
  MessageOutlined,
  DeleteOutlined
} from '@ant-design/icons-vue'
import { kbApi } from '@/api'

const router = useRouter()
const loading = ref(false)
const creating = ref(false)
const kbList = ref([])
const showCreateModal = ref(false)
const formData = ref({
  name: '',
  desc: ''
})

const columns = [
  { title: 'ID', dataIndex: 'id', key: 'id', width: 80 },
  { title: '知识库名称', dataIndex: 'name', key: 'name' },
  { title: '简介', dataIndex: 'desc', key: 'desc', ellipsis: true },
  { title: '文件数量', dataIndex: 'file_count', key: 'file_count' },
  { title: '创建时间', dataIndex: 'create_time', key: 'create_time' },
  { title: '操作', key: 'action',  fixed: 'right', width: 300 }
]

const fetchList = async () => {
  loading.value = true
  try {
    const res = await kbApi.list()
    kbList.value = res.results || res.data || res || []
  } catch (e) {
    message.error('获取知识库列表失败')
  } finally {
    loading.value = false
  }
}

const handleCreate = async () => {
  if (!formData.value.name.trim()) {
    message.warning('请输入知识库名称')
    return
  }
  creating.value = true
  try {
    await kbApi.create(formData.value)
    message.success('创建成功')
    showCreateModal.value = false
    formData.value = { name: '', desc: '' }
    fetchList()
  } catch (e) {
    message.error('创建失败')
  } finally {
    creating.value = false
  }
}

const handleDelete = async (id) => {
  try {
    await kbApi.delete(id)
    message.success('删除成功')
    fetchList()
  } catch (e) {
    message.error('删除失败')
  }
}

const goToDetail = (id) => {
  router.push(`/knowledge/${id}`)
}

const goToChat = (id) => {
  router.push(`/chat/${id}`)
}

const formatDate = (dateStr) => {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('zh-CN')
}

onMounted(() => {
  fetchList()
})
</script>

<style scoped>
.knowledge-base {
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
