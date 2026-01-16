/**
 * Vue Router 路由配置
 * 定义应用的页面路由
 */
import { createRouter, createWebHashHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    name: 'Dashboard',
    component: () => import('@/views/Dashboard.vue'),
    meta: { title: '仪表盘' }
  },
  {
    path: '/tasks',
    name: 'Tasks',
    component: () => import('@/views/TaskManagement.vue'),
    meta: { title: '任务管理' }
  },
  {
    path: '/crawler',
    name: 'DataCrawler',
    component: () => import('@/views/DataCrawler.vue'),
    meta: { title: '数据采集' }
  },
  // 保留旧路由用于向后兼容
  {
    path: '/crawler/xhs',
    name: 'XhsCrawler',
    component: () => import('@/views/XhsCrawler.vue'),
    meta: { title: '小红书采集' }
  },
  {
    path: '/crawler/douyin',
    name: 'DouyinCrawler',
    component: () => import('@/views/DouyinCrawler.vue'),
    meta: { title: '抖音采集' }
  },
  {
    path: '/crawler/kuaishou',
    name: 'KuaishouCrawler',
    component: () => import('@/views/KuaishouCrawler.vue'),
    meta: { title: '快手采集' }
  },
  {
    path: '/data',
    name: 'Data',
    component: () => import('@/views/DataDisplay.vue'),
    meta: { title: '数据中心' }
  },
  {
    path: '/accounts',
    name: 'Accounts',
    component: () => import('@/views/AccountManagement.vue'),
    meta: { title: '账号管理' }
  },
  {
    path: '/settings',
    name: 'Settings',
    component: () => import('@/views/Settings.vue'),
    meta: { title: '系统设置' }
  }
]

const router = createRouter({
  history: createWebHashHistory(),
  routes
})

// 路由守卫 - 设置页面标题
router.beforeEach((to, _from, next) => {
  document.title = `${to.meta.title || 'CNews'} - 舆情监控系统`
  next()
})

export default router
