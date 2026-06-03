<template>
  <div class="page-container" v-loading="loading">
    <template v-if="detail">
      <el-row :gutter="20">
        <el-col :span="16">
          <el-card>
            <template #header>
              <div class="card-header">
                <span>{{ detail.assignment_title }} - 提交详情</span>
                <el-tag :type="getStatusType(detail.status)">{{ getStatusLabel(detail.status) }}</el-tag>
              </div>
            </template>

            <el-descriptions :column="2" border>
              <el-descriptions-item label="学生">{{ detail.student_name }}</el-descriptions-item>
              <el-descriptions-item label="文件名">{{ detail.file_name }}</el-descriptions-item>
              <el-descriptions-item label="提交时间" :span="2">{{ formatDate(detail.submitted_at) }}</el-descriptions-item>
            </el-descriptions>

            <h3 style="margin: 20px 0 10px">提交代码</h3>
            <div class="code-preview">{{ detail.code_content }}</div>
          </el-card>

          <el-card v-if="detail.evaluation" style="margin-top: 20px">
            <template #header>
              <div class="card-header">
                <span>大模型评价报告</span>
                <el-tag v-if="detail.evaluation.static_analysis?.llm_model" type="primary" size="small">
                  {{ detail.evaluation.static_analysis.llm_model }}
                </el-tag>
              </div>
            </template>

            <div class="eval-section">
              <h4>总体评价</h4>
              <p>{{ detail.evaluation.summary }}</p>
            </div>

            <el-row :gutter="20">
              <el-col :span="12">
                <div class="eval-section">
                  <h4>优点</h4>
                  <p>{{ detail.evaluation.strengths }}</p>
                </div>
              </el-col>
              <el-col :span="12">
                <div class="eval-section">
                  <h4>不足</h4>
                  <p>{{ detail.evaluation.weaknesses }}</p>
                </div>
              </el-col>
            </el-row>

            <div class="eval-section">
              <h4>改进建议</h4>
              <p>{{ detail.evaluation.suggestions }}</p>
            </div>
          </el-card>
        </el-col>

        <el-col :span="8">
          <el-card v-if="detail.evaluation">
            <template #header><span>评分详情</span></template>
            <div style="text-align: center; margin-bottom: 20px">
              <div :class="['score-badge', getScoreClass(detail.evaluation.total_score)]" style="font-size: 24px; padding: 8px 24px">
                {{ detail.evaluation.total_score }} 分
              </div>
              <div style="margin-top: 8px; color: #909399">{{ getScoreLabel(detail.evaluation.total_score) }}</div>
            </div>

            <div v-for="dim in dimensions" :key="dim.key" style="margin-bottom: 16px">
              <div style="display: flex; justify-content: space-between; margin-bottom: 4px">
                <span>{{ dim.label }}</span>
                <span>{{ detail.evaluation[dim.key] }}/25</span>
              </div>
              <el-progress
                :percentage="(detail.evaluation[dim.key] / 25) * 100"
                :color="dim.color"
                :show-text="false"
              />
            </div>

            <div ref="radarChart" class="chart-box" style="height: 280px; margin-top: 20px"></div>
          </el-card>

          <el-card v-else-if="detail.status === 'failed'" style="text-align: center; padding: 40px 0">
            <el-icon :size="48" color="#f56c6c"><CircleClose /></el-icon>
            <p style="margin-top: 16px; color: #f56c6c">大模型评价失败</p>
            <p style="margin-top: 8px; color: #909399; font-size: 13px">
              请检查 backend/.env 中的 LLM_API_KEY 配置，或联系教师重新评价
            </p>
            <el-button style="margin-top: 12px" @click="pollStatus">刷新状态</el-button>
          </el-card>

          <el-card v-else style="text-align: center; padding: 40px 0">
            <el-icon :size="48" color="#e6a23c"><Loading /></el-icon>
            <p style="margin-top: 16px; color: #909399">大模型正在评价中，请稍候...</p>
            <el-button style="margin-top: 12px" @click="pollStatus">刷新状态</el-button>
          </el-card>

          <el-card v-if="detail.evaluation?.static_analysis?.requirement_report" style="margin-top: 20px">
            <template #header>
              <span>大模型要求符合度（{{ detail.evaluation.static_analysis.requirement_report.fulfillment_rate }}%）</span>
            </template>
            <el-alert
              v-if="detail.evaluation.static_analysis.requirement_report.is_trivial"
              :title="detail.evaluation.static_analysis.requirement_report.trivial_reason"
              type="error"
              show-icon
              :closable="false"
              style="margin-bottom: 12px"
            />
            <div v-for="(item, i) in detail.evaluation.static_analysis.requirement_report.items" :key="i" class="req-item">
              <el-icon :color="item.fulfilled ? '#67c23a' : '#f56c6c'">
                <CircleCheck v-if="item.fulfilled" />
                <CircleClose v-else />
              </el-icon>
              <span>{{ item.text }}</span>
              <span v-if="!item.fulfilled" class="req-detail">{{ item.detail }}</span>
            </div>
          </el-card>

          <el-card v-if="detail.evaluation?.static_analysis" style="margin-top: 20px">
            <template #header><span>静态分析</span></template>
            <el-descriptions :column="1" border size="small">
              <el-descriptions-item label="代码行数">{{ detail.evaluation.static_analysis.line_count }}</el-descriptions-item>
              <el-descriptions-item label="函数数量">{{ detail.evaluation.static_analysis.function_count }}</el-descriptions-item>
              <el-descriptions-item label="类数量">{{ detail.evaluation.static_analysis.class_count }}</el-descriptions-item>
              <el-descriptions-item label="注释率">{{ detail.evaluation.static_analysis.comment_ratio }}%</el-descriptions-item>
              <el-descriptions-item label="语法检查">
                <el-tag :type="detail.evaluation.static_analysis.syntax_valid ? 'success' : 'danger'" size="small">
                  {{ detail.evaluation.static_analysis.syntax_valid ? '通过' : '未通过' }}
                </el-tag>
              </el-descriptions-item>
            </el-descriptions>
          </el-card>
        </el-col>
      </el-row>
    </template>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import * as echarts from 'echarts'
import api from '../api'
import { getScoreClass, getScoreLabel, getStatusType, getStatusLabel } from '../utils/helpers'

const route = useRoute()
const loading = ref(false)
const detail = ref(null)
const radarChart = ref(null)
let chartInstance = null
let pollTimer = null

const dimensions = [
  { key: 'correctness_score', label: '正确性', color: '#409eff' },
  { key: 'readability_score', label: '可读性', color: '#67c23a' },
  { key: 'architecture_score', label: '架构设计', color: '#e6a23c' },
  { key: 'style_score', label: '代码规范', color: '#f56c6c' },
]

function formatDate(d) {
  return new Date(d).toLocaleString('zh-CN')
}

function renderRadar() {
  if (!detail.value?.evaluation || !radarChart.value) return
  if (chartInstance) chartInstance.dispose()
  chartInstance = echarts.init(radarChart.value)
  const ev = detail.value.evaluation
  chartInstance.setOption({
    radar: {
      indicator: [
        { name: '正确性', max: 25 },
        { name: '可读性', max: 25 },
        { name: '架构设计', max: 25 },
        { name: '代码规范', max: 25 },
      ],
    },
    series: [{
      type: 'radar',
      data: [{
        value: [ev.correctness_score, ev.readability_score, ev.architecture_score, ev.style_score],
        areaStyle: { opacity: 0.3 },
      }],
    }],
  })
}

async function loadDetail() {
  const { data } = await api.get(`/submissions/${route.params.id}`)
  detail.value = data
  if (data.evaluation) {
    await nextTick()
    renderRadar()
  } else if (data.status === 'evaluating' || data.status === 'pending') {
    pollTimer = setTimeout(pollStatus, 3000)
  }
}

async function pollStatus() {
  await loadDetail()
}

onMounted(async () => {
  loading.value = true
  try {
    await loadDetail()
  } finally {
    loading.value = false
  }
})

onUnmounted(() => {
  if (pollTimer) clearTimeout(pollTimer)
  if (chartInstance) chartInstance.dispose()
})
</script>

<style scoped>
.req-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 0;
  border-bottom: 1px solid #ebeef5;
  font-size: 14px;
}
.req-detail {
  color: #909399;
  font-size: 12px;
  margin-left: auto;
}
</style>
