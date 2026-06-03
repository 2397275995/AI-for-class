import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '../api'

export const useUserStore = defineStore('user', () => {
  const token = ref(localStorage.getItem('token') || '')
  const user = ref(JSON.parse(localStorage.getItem('user') || 'null'))

  const isLoggedIn = computed(() => !!token.value)
  const isTeacher = computed(() => user.value?.role === 'teacher' || user.value?.role === 'admin')
  const isStudent = computed(() => user.value?.role === 'student')

  async function login(username, password) {
    const { data: tokenData } = await api.post('/auth/login', { username, password })
    token.value = tokenData.access_token
    localStorage.setItem('token', tokenData.access_token)

    const { data: userData } = await api.get('/auth/me')
    user.value = userData
    localStorage.setItem('user', JSON.stringify(userData))
    return userData
  }

  async function register(form) {
    await api.post('/auth/register', form)
  }

  function logout() {
    token.value = ''
    user.value = null
    localStorage.removeItem('token')
    localStorage.removeItem('user')
  }

  return { token, user, isLoggedIn, isTeacher, isStudent, login, register, logout }
})
