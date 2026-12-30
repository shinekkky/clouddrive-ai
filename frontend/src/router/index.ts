import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    component: () => import('@/layouts/MobileLayout.vue'),
    children: [
      { path: '', name: 'home', component: () => import('@/pages/HomePage.vue'), meta: { title: '首页' } },
      { path: 'search', name: 'search', component: () => import('@/pages/SearchPage.vue'), meta: { title: '搜索' } },
      { path: 'files', name: 'files', component: () => import('@/pages/FilesPage.vue'), meta: { title: '文件' } },
      { path: 'assistant', name: 'assistant', component: () => import('@/pages/AssistantPage.vue'), meta: { title: 'AI 助手' } },
      { path: 'organization', name: 'organization', component: () => import('@/pages/OrganizationPage.vue'), meta: { title: '智能整理' } },
      { path: 'recommendation', name: 'recommendation', component: () => import('@/pages/RecommendationPage.vue'), meta: { title: '智能推荐' } },
      { path: 'status', name: 'status', component: () => import('@/pages/StatusPage.vue'), meta: { title: '功能状态' } },
    ],
  },
  {
    path: '/analytics',
    component: () => import('@/layouts/AdminLayout.vue'),
    children: [
      { path: '', name: 'analytics', component: () => import('@/pages/AnalyticsPage.vue'), meta: { title: '产品分析' } },
    ],
  },
]

export const router = createRouter({
  history: createWebHistory(),
  routes,
})
