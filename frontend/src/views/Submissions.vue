<template>
  <div class="page-container">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>提交记录</span>
        </div>
      </template>

      <el-table :data="submissions" stripe v-loading="loading">
        <el-table-column prop="assignment_title" label="作业" min-width="180" />
        <el-table-column v-if="userStore.isTeacher" prop="student_name" label="学生" width="120" />
        <el-table-column prop="file_name" label="文件名" width="140" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" size="small">{{ getStatusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="submitted_at" label="提交时间" width="180">
          <template #default="{ row }">{{ formatDate(row.submitted_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button text type="primary" @click="$router.push(`/submissions/${row.id}`)">查看评价</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '../api'
import { useUserStore } from '../stores/user'
import { getStatusType, getStatusLabel } from '../utils/helpers'

const userStore = useUserStore()
const submissions = ref([])
const loading = ref(false)

function formatDate(d) {
  return new Date(d).toLocaleString('zh-CN')
}

onMounted(async () => {
  loading.value = true
  try {
    const { data } = await api.get('/submissions')
    submissions.value = data
  } finally {
    loading.value = false
  }
})
</script>
