import { createRouter, createWebHistory } from 'vue-router'
import { getAdminToken } from '@/stores/auth'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/demo',
      name: 'demo',
      component: () => import('@/views/DemoVoiceView.vue'),
      meta: { title: 'Voice Demo', bare: true },
    },
    {
      path: '/',
      name: 'home',
      component: () => import('@/views/HomeView.vue'),
      meta: { title: 'Home' },
    },
    {
      path: '/chat',
      name: 'chat',
      component: () => import('@/views/ChatView.vue'),
      meta: { title: 'Text Chat' },
    },
    {
      path: '/doctors',
      name: 'doctors',
      component: () => import('@/views/DoctorsView.vue'),
      meta: { title: 'Doctors' },
    },
    {
      path: '/departments',
      name: 'departments',
      component: () => import('@/views/DepartmentsView.vue'),
      meta: { title: 'Departments' },
    },
    {
      path: '/appointments',
      name: 'appointments',
      component: () => import('@/views/AppointmentsView.vue'),
      meta: { title: 'Appointments' },
    },
    {
      path: '/admin/login',
      name: 'admin-login',
      component: () => import('@/views/admin/AdminLoginView.vue'),
      meta: { title: 'Admin Login', bare: true },
    },
    {
      path: '/admin',
      component: () => import('@/views/admin/AdminLayout.vue'),
      meta: { requiresAuth: true, bare: true },
      children: [
        { path: '', redirect: '/admin/overview' },
        {
          path: 'overview',
          name: 'admin-overview',
          component: () => import('@/views/admin/AdminOverviewView.vue'),
          meta: { title: 'Overview', requiresAuth: true },
        },
        {
          path: 'doctors',
          name: 'admin-doctors',
          component: () => import('@/views/admin/AdminDoctorsView.vue'),
          meta: { title: 'Doctors', requiresAuth: true },
        },
        {
          path: 'departments',
          name: 'admin-departments',
          component: () => import('@/views/admin/AdminDepartmentsView.vue'),
          meta: { title: 'Departments', requiresAuth: true },
        },
        {
          path: 'availability',
          name: 'admin-availability',
          component: () => import('@/views/admin/AdminAvailabilityView.vue'),
          meta: { title: 'Availability', requiresAuth: true },
        },
        {
          path: 'slots',
          name: 'admin-slots',
          component: () => import('@/views/admin/AdminSlotsView.vue'),
          meta: { title: 'Time Slots', requiresAuth: true },
        },
        {
          path: 'profile',
          name: 'admin-profile',
          component: () => import('@/views/admin/AdminProfileView.vue'),
          meta: { title: 'Profile', requiresAuth: true },
        },
      ],
    },
    { path: '/call', redirect: '/demo' },
    { path: '/admin-old', redirect: '/admin/overview' },
  ],
  scrollBehavior() {
    return { top: 0 }
  },
})

router.beforeEach((to) => {
  if (to.meta.requiresAuth && !getAdminToken()) {
    return { name: 'admin-login', query: { redirect: to.fullPath } }
  }
  if (to.name === 'admin-login' && getAdminToken()) {
    return { path: '/admin/overview' }
  }
})

router.afterEach((to) => {
  document.title = `${to.meta.title ?? 'Receptionist'} — SDM Hospital`
})

export default router
