import { createRouter, createWebHashHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'

const routes: RouteRecordRaw[] = [
  { path: '/', redirect: '/quotes' },
  { path: '/quotes', name: 'quotes', component: () => import('../pages/Quotes.vue'), meta: { title: '行情' } },
  { path: '/watchlist', name: 'watchlist', component: () => import('../pages/Watchlist.vue'), meta: { title: '自选' } },
  { path: '/market', name: 'market', component: () => import('../pages/Market.vue'), meta: { title: '市场' } },
  { path: '/research', name: 'research', component: () => import('../pages/Research.vue'), meta: { title: '研究' } },
  { path: '/profile', name: 'profile', component: () => import('../pages/Profile.vue'), meta: { title: '我的' } },
  { path: '/stock/:code', name: 'stock', component: () => import('../pages/StockDetail.vue'),
    meta: { title: '个股详情', detail: true } },
  // 兼容历史入口
  { path: '/overview', redirect: '/quotes' },
  { path: '/terminal', redirect: '/stock/600519' },
  { path: '/indicators', redirect: '/research' },
  { path: '/strategies', redirect: '/research' },
  { path: '/performance', redirect: '/research' },
  { path: '/sentiment', redirect: '/market' },
  { path: '/data', redirect: '/market' },
  { path: '/system', redirect: '/profile' },
]
export default createRouter({ history: createWebHashHistory(), routes })
