<template>
  <div class="page-container">
    <el-row :gutter="20" v-if="overview">
      <el-col :span="6" v-for="item in statCards" :key="item.label">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="label">{{ item.label }}</div>
            <div class="value">{{ item.value }}</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="userStore.isTeacher ? 12 : 24">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>最近作业</span>
              <el-button text type="primary" @click="$router.push('/assignments')">查看全部</el-button>
            </div>
          </template>
          <el-table :data="assignments.slice(0, 5)" stripe>
            <el-table-column prop="title" label="作业名称" />
            <el-table-column prop="language" label="语言" width="80" />
            <el-table-column prop="submission_count" label="提交数" width="80" />
            <el-table-column label="操作" width="80">
              <template #default="{ row }">
                <el-button text type="primary" @click="$router.push(`/assignments/${row.id}`)">查看</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>

      <el-col :span="12" v-if="userStore.isTeacher">
        <el-card>
          <template #header><span>班级列表</span></template>
          <el-empty v-if="!overview?.classes?.length" description="暂无班级数据" />
          <div v-else class="class-list">
            <el-tag
              v-for="cls in overview.classes"
              :key="cls"
              size="large"
              class="class-tag"
              @click="$router.push({ path: '/reports', query: { class: cls } })"
            >
              {{ cls }}
            </el-tag>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px" v-if="userStore.isStudent">
      <el-col :span="24">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>我的最近提交</span>
              <el-button text type="primary" @click="$router.push('/submissions')">查看全部</el-button>
            </div>
          </template>
          <el-table :data="submissions.slice(0, 5)" stripe>
            <el-table-column prop="assignment_title" label="作业" />
            <el-table-column prop="status" label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="getStatusType(row.status)" size="small">{{ getStatusLabel(row.status) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="submitted_at" label="提交时间" width="180">
              <template #default="{ row }">{{ formatDate(row.submitted_at) }}</template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '../api'
import { useUserStore } from '../stores/user'
import { getStatusType, getStatusLabel } from '../utils/helpers'

const userStore = useUserStore()
const overview = ref(null)
const assignments = ref([])
const submissions = ref([])

const statCards = computed(() => {
  if (userStore.isTeacher && overview.value) {
    return [
      { label: '学生总数', value: overview.value.total_students },
      { label: '作业总数', value: overview.value.total_assignments },
      { label: '提交总数', value: overview.value.total_submissions },
      { label: '平均分', value: overview.value.average_score },
    ]
  }
  return [
    { label: '可用作业', value: assignments.value.length },
    { label: '我的提交', value: submissions.value.length },
    { label: '已完成评价', value: submissions.value.filter(s => s.status === 'completed').length },
    { label: '待评价', value: submissions.value.filter(s => s.status !== 'completed').length },
  ]
})

function formatDate(d) {
  return new Date(d).toLocaleString('zh-CN')
}

onMounted(async () => {
  const [assignRes, subRes] = await Promise.all([
    api.get('/assignments'),
    api.get('/submissions'),
  ])
  assignments.value = assignRes.data
  submissions.value = subRes.data

  if (userStore.isTeacher) {
    const { data } = await api.get('/reports/overview')
    overview.value = data
  }
})
</script>

<style scoped>
.class-list {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

.class-tag {
  cursor: pointer;
  padding: 8px 16px;
}
</style>
