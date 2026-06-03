<template>
  <div class="page-container" v-loading="loading">
    <template v-if="report">
      <el-row :gutter="20">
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
        <el-col :span="12">
          <el-card>
            <template #header><span>能力雷达图</span></template>
            <div ref="radarChart" class="chart-box"></div>
          </el-card>
        </el-col>
        <el-col :span="12">
          <el-card>
            <template #header><span>近期成绩趋势</span></template>
            <div ref="lineChart" class="chart-box"></div>
          </el-card>
        </el-col>
      </el-row>

      <el-card style="margin-top: 20px">
        <template #header><span>个性化改进建议</span></template>
        <el-timeline>
          <el-timeline-item
            v-for="(s, i) in report.improvement_suggestions"
            :key="i"
            :type="i === 0 ? 'primary' : 'info'"
          >
            {{ s }}
          </el-timeline-item>
        </el-timeline>
      </el-card>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick, onUnmounted } from 'vue'
import * as echarts from 'echarts'
import api from '../api'

const loading = ref(false)
const report = ref(null)
const radarChart = ref(null)
const lineChart = ref(null)
let radarInstance = null
let lineInstance = null

const statCards = computed(() => {
  if (!report.value) return []
  const r = report.value
  return [
    { label: '提交次数', value: r.total_submissions },
    { label: '平均分', value: r.average_score },
    { label: '最高分', value: r.best_score },
    { label: '班级', value: r.class_name || '-' },
  ]
})

function renderCharts() {
  if (!report.value) return

  if (radarChart.value) {
    if (radarInstance) radarInstance.dispose()
    radarInstance = echarts.init(radarChart.value)
    const radar = report.value.skill_radar
    const keys = Object.keys(radar)
    radarInstance.setOption({
      radar: {
        indicator: keys.map(k => ({ name: k, max: 25 })),
      },
      series: [{
        type: 'radar',
        data: [{ value: keys.map(k => radar[k]), areaStyle: { opacity: 0.3 } }],
      }],
    })
  }

  if (lineChart.value) {
    if (lineInstance) lineInstance.dispose()
    lineInstance = echarts.init(lineChart.value)
    const scores = [...report.value.recent_scores].reverse()
    lineInstance.setOption({
      tooltip: { trigger: 'axis' },
      xAxis: {
        type: 'category',
        data: scores.map(s => s.assignment_title?.slice(0, 8) || ''),
        axisLabel: { rotate: 30 },
      },
      yAxis: { type: 'value', name: '分数', max: 100 },
      series: [{
        type: 'line',
        data: scores.map(s => s.score),
        smooth: true,
        areaStyle: { opacity: 0.15 },
        itemStyle: { color: '#409eff' },
      }],
    })
  }
}

onMounted(async () => {
  loading.value = true
  try {
    const { data } = await api.get('/reports/my')
    report.value = data
    await nextTick()
    renderCharts()
  } finally {
    loading.value = false
  }
})

onUnmounted(() => {
  if (radarInstance) radarInstance.dispose()
  if (lineInstance) lineInstance.dispose()
})
</script>
