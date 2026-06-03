<template>
  <el-container class="layout-container">
    <el-aside width="220px" class="sidebar">
      <div class="logo">
        <el-icon :size="24"><Monitor /></el-icon>
        <span>实训评价系统</span>
      </div>
      <el-menu
        :default-active="route.path"
        router
        background-color="#1d2b3a"
        text-color="#bfcbd9"
        active-text-color="#409eff"
      >
        <el-menu-item index="/dashboard">
          <el-icon><Odometer /></el-icon>
          <span>工作台</span>
        </el-menu-item>
        <el-menu-item index="/assignments">
          <el-icon><Document /></el-icon>
          <span>实训作业</span>
        </el-menu-item>
        <el-menu-item index="/submissions">
          <el-icon><Upload /></el-icon>
          <span>提交记录</span>
        </el-menu-item>
        <el-menu-item v-if="userStore.isTeacher" index="/reports">
          <el-icon><DataAnalysis /></el-icon>
          <span>统计报表</span>
        </el-menu-item>
        <el-menu-item v-if="userStore.isStudent" index="/my-report">
          <el-icon><TrendCharts /></el-icon>
          <span>我的报告</span>
        </el-menu-item>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="header">
        <span class="page-title">{{ pageTitle }}</span>
        <div class="header-right">
          <el-tag :type="userStore.isTeacher ? 'warning' : 'success'" size="small">
            {{ roleLabel }}
          </el-tag>
          <span class="username">{{ userStore.user?.full_name || userStore.user?.username }}</span>
          <el-button text @click="handleLogout">
            <el-icon><SwitchButton /></el-icon> 退出
          </el-button>
        </div>
      </el-header>
      <el-main class="main-content">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '../stores/user'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const pageTitle = computed(() => {
  const map = {
    '/dashboard': '工作台',
    '/assignments': '实训作业',
    '/submissions': '提交记录',
    '/reports': '统计报表',
    '/my-report': '我的报告',
  }
  if (route.path.startsWith('/assignments/')) return '作业详情'
  if (route.path.startsWith('/submissions/')) return '评价详情'
  return map[route.path] || '工作台'
})

const roleLabel = computed(() => {
  const roles = { teacher: '教师', student: '学生', admin: '管理员' }
  return roles[userStore.user?.role] || ''
})

function handleLogout() {
  userStore.logout()
  router.push('/login')
}
</script>

<style scoped>
.layout-container {
  min-height: 100vh;
}

.sidebar {
  background: #1d2b3a;
  overflow: hidden;
}

.logo {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 20px 16px;
  color: #fff;
  font-size: 16px;
  font-weight: 600;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}

.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #fff;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
  padding: 0 24px;
}

.page-title {
  font-size: 18px;
  font-weight: 600;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.username {
  color: #606266;
  font-size: 14px;
}

.main-content {
  background: #f0f2f5;
  min-height: calc(100vh - 60px);
}
</style>
