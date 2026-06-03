import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/Login.vue'),
    meta: { guest: true },
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('../views/Register.vue'),
    meta: { guest: true },
  },
  {
    path: '/',
    component: () => import('../layouts/MainLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      { path: '', redirect: '/dashboard' },
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('../views/Dashboard.vue'),
      },
      {
        path: 'assignments',
        name: 'Assignments',
        component: () => import('../views/Assignments.vue'),
      },
      {
        path: 'assignments/:id',
        name: 'AssignmentDetail',
        component: () => import('../views/AssignmentDetail.vue'),
      },
      {
        path: 'submissions',
        name: 'Submissions',
        component: () => import('../views/Submissions.vue'),
      },
      {
        path: 'submissions/:id',
        name: 'SubmissionDetail',
        component: () => import('../views/SubmissionDetail.vue'),
      },
      {
        path: 'reports',
        name: 'Reports',
        component: () => import('../views/Reports.vue'),
        meta: { teacher: true },
      },
      {
        path: 'my-report',
        name: 'MyReport',
        component: () => import('../views/MyReport.vue'),
        meta: { student: true },
      },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  const user = JSON.parse(localStorage.getItem('user') || 'null')

  if (to.meta.requiresAuth && !token) {
    next('/login')
  } else if (to.meta.guest && token) {
    next('/dashboard')
  } else if (to.meta.teacher && user?.role === 'student') {
    next('/dashboard')
  } else if (to.meta.student && user?.role !== 'student') {
    next('/dashboard')
  } else {
    next()
  }
})

export default router
