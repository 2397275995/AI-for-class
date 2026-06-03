<template>
  <div class="page-container">
    <el-card style="margin-bottom: 20px">
      <el-form inline>
        <el-form-item label="选择班级">
          <el-select v-model="selectedClass" placeholder="请选择班级" @change="loadClassReport">
            <el-option v-for="cls in classes" :key="cls" :label="cls" :value="cls" />
          </el-select>
        </el-form-item>
      </el-form>
    </el-card>

    <template v-if="classReport">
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
            <template #header><span>成绩分布</span></template>
            <div ref="distChart" class="chart-box"></div>
          </el-card>
        </el-col>
        <el-col :span="12">
          <el-card>
            <template #header><span>优秀学生 TOP5</span></template>
            <el-table :data="classReport.top_students" stripe>
              <el-table-column type="index" label="排名" width="60" />
              <el-table-column prop="name" label="姓名" />
              <el-table-column prop="avg_score" label="平均分" width="100">
                <template #default="{ row }">
                  <span :class="['score-badge', getScoreClass(row.avg_score)]">{{ row.avg_score }}</span>
                </template>
              </el-table-column>
              <el-table-column prop="submissions" label="提交数" width="80" />
            </el-table>
          </el-card>
        </el-col>
      </el-row>

      <el-card style="margin-top: 20px">
        <template #header><span>班级薄弱知识点</span></template>
        <el-alert
          v-for="(point, i) in classReport.weak_points"
          :key="i"
          :title="point"
          type="warning"
          show-icon
          :closable="false"
          style="margin-bottom: 8px"
        />
      </el-card>
    </template>

    <el-empty v-else description="请选择班级查看报表" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick, onUnmounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import * as echarts from 'echarts'
import api from '../api'
import { getScoreClass } from '../utils/helpers'

const route = useRoute()
const classes = ref([])
const selectedClass = ref('')
const classReport = ref(null)
const distChart = ref(null)
let chartInstance = null

const statCards = computed(() => {
  if (!classReport.value) return []
  const r = classReport.value
  return [
    { label: '学生人数', value: r.total_students },
    { label: '提交总数', value: r.total_submissions },
    { label: '平均分', value: r.average_score },
    { label: '及格率', value: r.pass_rate + '%' },
  ]
})

function renderDistChart() {
  if (!classReport.value || !distChart.value) return
  if (chartInstance) chartInstance.dispose()
  chartInstance = echarts.init(distChart.value)
  const dist = classReport.value.score_distribution
  chartInstance.setOption({
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: dist.map(d => d.range) },
    yAxis: { type: 'value', name: '人数' },
    series: [{
      type: 'bar',
      data: dist.map(d => d.count),
      itemStyle: {
        color: (params) => {
          const colors = ['#f56c6c', '#e6a23c', '#409eff', '#67c23a', '#529b2e']
          return colors[params.dataIndex] || '#409eff'
        },
      },
      barWidth: '50%',
    }],
  })
}

async function loadClassReport() {
  if (!selectedClass.value) return
  const { data } = await api.get(`/reports/class/${encodeURIComponent(selectedClass.value)}`)
  classReport.value = data
  await nextTick()
  renderDistChart()
}

onMounted(async () => {
  const { data } = await api.get('/reports/overview')
  classes.value = data.classes || []
  if (route.query.class) {
    selectedClass.value = route.query.class
    await loadClassReport()
  } else if (classes.value.length) {
    selectedClass.value = classes.value[0]
    await loadClassReport()
  }
})

onUnmounted(() => {
  if (chartInstance) chartInstance.dispose()
})
</script>
