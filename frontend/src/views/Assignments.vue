<template>
  <div class="page-container">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>实训作业列表</span>
          <el-button v-if="userStore.isTeacher" type="primary" @click="showCreate = true">
            <el-icon><Plus /></el-icon> 发布作业
          </el-button>
        </div>
      </template>

      <el-table :data="assignments" stripe v-loading="loading">
        <el-table-column prop="title" label="作业名称" min-width="200" />
        <el-table-column prop="language" label="语言" width="100">
          <template #default="{ row }">
            <el-tag size="small">{{ row.language }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="class_name" label="班级" width="150" />
        <el-table-column prop="submission_count" label="提交数" width="80" />
        <el-table-column prop="max_score" label="满分" width="80" />
        <el-table-column prop="created_at" label="发布时间" width="180">
          <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button text type="primary" @click="$router.push(`/assignments/${row.id}`)">详情</el-button>
            <el-button v-if="userStore.isTeacher" text type="danger" @click="handleDelete(row.id)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="showCreate" title="发布新作业" width="600px">
      <el-form :model="form" label-width="80px">
        <el-form-item label="标题" required>
          <el-input v-model="form.title" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="要求">
          <el-input v-model="form.requirements" type="textarea" :rows="4" placeholder="每行一条要求" />
        </el-form-item>
        <el-form-item label="语言">
          <el-select v-model="form.language">
            <el-option label="Python" value="python" />
            <el-option label="Java" value="java" />
            <el-option label="C/C++" value="cpp" />
            <el-option label="JavaScript" value="javascript" />
          </el-select>
        </el-form-item>
        <el-form-item label="班级">
          <el-input v-model="form.class_name" placeholder="如：软件工程2401" />
        </el-form-item>
        <el-form-item label="满分">
          <el-input-number v-model="form.max_score" :min="1" :max="100" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreate = false">取消</el-button>
        <el-button type="primary" :loading="creating" @click="handleCreate">发布</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '../api'
import { useUserStore } from '../stores/user'

const userStore = useUserStore()
const assignments = ref([])
const loading = ref(false)
const showCreate = ref(false)
const creating = ref(false)
const form = ref({
  title: '',
  description: '',
  requirements: '',
  language: 'python',
  class_name: '',
  max_score: 100,
})

function formatDate(d) {
  return new Date(d).toLocaleString('zh-CN')
}

async function loadData() {
  loading.value = true
  try {
    const { data } = await api.get('/assignments')
    assignments.value = data
  } finally {
    loading.value = false
  }
}

async function handleCreate() {
  if (!form.value.title) {
    ElMessage.warning('请输入作业标题')
    return
  }
  creating.value = true
  try {
    await api.post('/assignments', form.value)
    ElMessage.success('发布成功')
    showCreate.value = false
    form.value = { title: '', description: '', requirements: '', language: 'python', class_name: '', max_score: 100 }
    await loadData()
  } finally {
    creating.value = false
  }
}

async function handleDelete(id) {
  await ElMessageBox.confirm('确定删除该作业？', '提示', { type: 'warning' })
  await api.delete(`/assignments/${id}`)
  ElMessage.success('已删除')
  await loadData()
}

onMounted(loadData)
</script>
