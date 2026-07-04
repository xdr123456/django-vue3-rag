<template>
  <a-layout class="layout">
    <a-layout-sider width="240" theme="dark" :collapsed="collapsed">
      <div class="logo">
        <robot-outlined :style="{ fontSize: '28px' }" />
        <span v-if="!collapsed" class="logo-text">知识库智能体</span>
      </div>
      <a-menu
        theme="dark"
        mode="inline"
        :selected-keys="selectedKeys"
        @click="handleMenuClick"
      >
        <a-menu-item key="knowledge">
          <book-outlined />
          <span>知识库管理</span>
        </a-menu-item>
      </a-menu>
    </a-layout-sider>
    <a-layout>
      <a-layout-header class="header">
        <span class="header-title">知识库智能体平台</span>
      </a-layout-header>
      <a-layout-content class="content">
        <router-view />
      </a-layout-content>
    </a-layout>
  </a-layout>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { RobotOutlined, BookOutlined } from '@ant-design/icons-vue'

const collapsed = ref(false)
const route = useRoute()
const router = useRouter()

const selectedKeys = computed(() => {
  if (route.path.startsWith('/knowledge')) {
    return ['knowledge']
  }
  return [route.name]
})

const handleMenuClick = ({ key }) => {
  if (key === 'knowledge') {
    router.push('/knowledge')
  }
}
</script>

<style scoped>
.layout {
  height: 100vh;
}

.logo {
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  color: white;
  font-size: 18px;
  font-weight: bold;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.logo-text {
  white-space: nowrap;
}

.header {
  background: white;
  padding: 0 24px;
  display: flex;
  align-items: center;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.header-title {
  font-size: 18px;
  font-weight: 600;
  color: #1f1f1f;
}

.content {
  margin: 24px;
  padding: 24px;
  background: white;
  border-radius: 8px;
  min-height: calc(100vh - 64px - 48px);
}
</style>
