export function getScoreClass(score) {
  if (score >= 90) return 'score-excellent'
  if (score >= 80) return 'score-good'
  if (score >= 60) return 'score-pass'
  return 'score-fail'
}

export function getScoreLabel(score) {
  if (score >= 90) return '优秀'
  if (score >= 80) return '良好'
  if (score >= 60) return '及格'
  return '不及格'
}

export function getStatusType(status) {
  const map = {
    pending: 'info',
    evaluating: 'warning',
    completed: 'success',
    failed: 'danger',
  }
  return map[status] || 'info'
}

export function getStatusLabel(status) {
  const map = {
    pending: '待评价',
    evaluating: '评价中',
    completed: '已完成',
    failed: '评价失败',
  }
  return map[status] || status
}
