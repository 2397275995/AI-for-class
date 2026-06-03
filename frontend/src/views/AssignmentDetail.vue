<template>
  <div class="page-container" v-loading="loading">
    <el-row :gutter="20" v-if="assignment">
      <el-col :span="16">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>{{ assignment.title }}</span>
              <el-tag>{{ assignment.language }}</el-tag>
            </div>
          </template>
          <el-descriptions :column="2" border>
            <el-descriptions-item label="班级">{{ assignment.class_name || '全部' }}</el-descriptions-item>
            <el-descriptions-item label="满分">{{ assignment.max_score }}</el-descriptions-item>
            <el-descriptions-item label="提交数">{{ assignment.submission_count }}</el-descriptions-item>
            <el-descriptions-item label="发布时间">{{ formatDate(assignment.created_at) }}</el-descriptions-item>
          </el-descriptions>

          <div style="margin-top: 20px">
            <h3>作业描述</h3>
            <p style="margin-top: 8px; line-height: 1.8; white-space: pre-wrap">{{ assignment.description }}</p>
          </div>

          <div style="margin-top: 20px">
            <h3>作业要求</h3>
            <p style="margin-top: 8px; line-height: 1.8; white-space: pre-wrap">{{ assignment.requirements }}</p>
          </div>
        </el-card>

        <el-card style="margin-top: 20px" v-if="userStore.isStudent">
          <template #header><span>提交代码</span></template>
          <el-alert
            v-if="!llmReady"
            title="大模型未配置，无法提交评价。请在 backend/.env 中设置 LLM_API_KEY 后重启后端。"
            type="error"
            show-icon
            :closable="false"
            style="margin-bottom: 16px"
          />
          <el-tabs v-model="submitTab">
            <el-tab-pane label="在线编写" name="code">
              <el-input
                v-model="codeContent"
                type="textarea"
                :rows="15"
                placeholder="在此粘贴或编写你的代码..."
                style="font-family: Consolas, monospace"
              />
            </el-tab-pane>
            <el-tab-pane label="文件上传" name="file">
              <el-upload
                drag
                :auto-upload="false"
                :limit="1"
                accept=".py,.java,.cpp,.c,.js,.ts,.txt"
                :on-change="handleFileChange"
              >
                <el-icon :size="40"><Upload /></el-icon>
                <div>拖拽文件到此处，或点击上传</div>
                <template #tip>
                  <div class="el-upload__tip">支持 .py .java .cpp .js 等代码文件，最大 10MB</div>
                </template>
              </el-upload>
            </el-tab-pane>
          </el-tabs>
          <div style="margin-top: 16px; text-align: right">
            <el-button type="primary" :loading="submitting" :disabled="!llmReady" @click="handleSubmit">
              提交并由大模型评价
            </el-button>
          </div>
        </el-card>
      </el-col>

      <el-col :span="8">
        <el-card>
          <template #header><span>提交记录</span></template>
          <el-empty v-if="!submissions.length" description="暂无提交" />
          <div v-for="sub in submissions" :key="sub.id" class="sub-item" @click="$router.push(`/submissions/${sub.id}`)">
            <div class="sub-header">
              <span>{{ sub.student_name || '我' }}</span>
              <el-tag :type="getStatusType(sub.status)" size="small">{{ getStatusLabel(sub.status) }}</el-tag>
            </div>
            <div class="sub-time">{{ formatDate(sub.submitted_at) }}</div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api'
import { useUserStore } from '../stores/user'
import { getStatusType, getStatusLabel } from '../utils/helpers'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const loading = ref(false)
const submitting = ref(false)
const assignment = ref(null)
const submissions = ref([])
const codeContent = ref('')
const submitTab = ref('code')
const uploadFile = ref(null)
const llmReady = ref(true)

function formatDate(d) {
  return new Date(d).toLocaleString('zh-CN')
}

function handleFileChange(file) {
  uploadFile.value = file.raw
}

async function handleSubmit() {
  submitting.value = true
  try {
    if (submitTab.value === 'file' && uploadFile.value) {
      const formData = new FormData()
      formData.append('assignment_id', route.params.id)
      formData.append('file', uploadFile.value)
      const { data } = await api.post('/submissions/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      ElMessage.success('提交成功，正在评价中...')
      router.push(`/submissions/${data.id}`)
    } else {
      if (!codeContent.value.trim()) {
        ElMessage.warning('请输入代码')
        return
      }
      const { data } = await api.post('/submissions', {
        assignment_id: Number(route.params.id),
        code_content: codeContent.value,
      })
      ElMessage.success('提交成功，正在评价中...')
      router.push(`/submissions/${data.id}`)
    }
  } finally {
    submitting.value = false
  }
}

onMounted(async () => {
  loading.value = true
  try {
    const [assignRes, subRes, llmRes] = await Promise.all([
      api.get(`/assignments/${route.params.id}`),
      api.get('/submissions', { params: { assignment_id: route.params.id } }),
      api.get('/system/llm-status'),
    ])
    assignment.value = assignRes.data
    submissions.value = subRes.data
    llmReady.value = llmRes.data.configured
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.sub-item {
  padding: 12px;
  border-bottom: 1px solid #ebeef5;
  cursor: pointer;
  transition: background 0.2s;
}

.sub-item:hover {
  background: #f5f7fa;
}

.sub-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.sub-time {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}
</style>
