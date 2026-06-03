<template>
  <div class="login-bg">
    <div class="login-card">
      <div class="login-title">
        <h1>软件实训智能评价系统</h1>
        <p>基于大模型技术的实训教学结果检查评价与报表系统</p>
      </div>

      <el-form :model="form" @submit.prevent="handleLogin">
        <el-form-item>
          <el-input v-model="form.username" placeholder="用户名" prefix-icon="User" size="large" />
        </el-form-item>
        <el-form-item>
          <el-input
            v-model="form.password"
            type="password"
            placeholder="密码"
            prefix-icon="Lock"
            size="large"
            show-password
            @keyup.enter="handleLogin"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" size="large" style="width: 100%" :loading="loading" @click="handleLogin">
            登 录
          </el-button>
        </el-form-item>
      </el-form>

      <div style="text-align: center; color: #909399; font-size: 13px">
        还没有账号？
        <router-link to="/register" style="color: #409eff">立即注册</router-link>
      </div>

      <el-divider>演示账号</el-divider>
      <div class="demo-accounts">
        <el-tag class="demo-tag" @click="fillDemo('teacher', '123456')">教师: teacher / 123456</el-tag>
        <el-tag class="demo-tag" type="success" @click="fillDemo('student1', '123456')">学生: student1 / 123456</el-tag>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '../stores/user'

const router = useRouter()
const userStore = useUserStore()
const loading = ref(false)
const form = ref({ username: '', password: '' })

function fillDemo(username, password) {
  form.value.username = username
  form.value.password = password
}

async function handleLogin() {
  if (!form.value.username || !form.value.password) {
    ElMessage.warning('请输入用户名和密码')
    return
  }
  loading.value = true
  try {
    await userStore.login(form.value.username, form.value.password)
    ElMessage.success('登录成功')
    router.push('/dashboard')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.demo-accounts {
  display: flex;
  flex-direction: column;
  gap: 8px;
  align-items: center;
}

.demo-tag {
  cursor: pointer;
}
</style>
