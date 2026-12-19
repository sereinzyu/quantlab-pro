import { createRouter, createWebHashHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'

const routes: RouteRecordRaw[] = [
  { path: '/', redirect: '/overview' },
  { path: '/overview', name: 'overview', component: () => import('../pages/Overview.vue'), meta: { title: '市场总览' } },
  { path: '/terminal', name: 'terminal', component: () => import('../pages/StockTerminal.vue'), meta: { title: '个股行情终端' } },
  { path: '/indicators', name: 'indicators', component: () => import('../pages/Indicators.vue'), meta: { title: '技术指标研究' } },
  { path: '/strategies', name: 'strategies', component: () => import('../pages/Strategies.vue'), meta: { title: '策略研究中心' } },
  { path: '/performance', name: 'performance', component: () => import('../pages/Performance.vue'), meta: { title: '绩效分析' } },
  { path: '/sentiment', name: 'sentiment', component: () => import('../pages/Sentiment.vue'), meta: { title: '市场情绪分析' } },
  { path: '/data', name: 'data', component: () => import('../pages/DataCenter.vue'), meta: { title: '数据管理中心' } },
  { path: '/system', name: 'system', component: () => import('../pages/SystemInfo.vue'), meta: { title: '系统管理' } },
]
export default createRouter({ history: createWebHashHistory(), routes })
