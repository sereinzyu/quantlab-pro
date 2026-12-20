<script setup lang="ts">
/** 三态响应式布局：
 *  >=1024 桌面：固定侧边导航
 *  768-1023 平板：侧边栏可折叠（默认折叠）
 *  <768 手机：侧边栏默认隐藏，顶部汉堡菜单 + 抽屉导航 + 遮罩
 * 穿模根因修复：手机端侧栏改用 fixed + transform，主内容 min-width:0 +
 * overflow-x:hidden，导航文字不再渲染进 60px 窄栏，且抽屉点击后自动关闭。
 */
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useMarketStore } from '../stores/market'
import DataNotice from '../components/DataNotice.vue'

const store = useMarketStore()
const route = useRoute()
const collapsed = ref(false)
const drawerOpen = ref(false)
const isMobile = ref(false)
const isTablet = ref(false)
const nav = [
  { path: '/overview', label: '市场总览', icon: 'DataLine' },
  { path: '/terminal', label: '个股行情终端', icon: 'TrendCharts' },
  { path: '/indicators', label: '技术指标研究', icon: 'Histogram' },
  { path: '/strategies', label: '策略研究中心', icon: 'Aim' },
  { path: '/performance', label: '绩效分析', icon: 'PieChart' },
  { path: '/sentiment', label: '市场情绪分析', icon: 'MagicStick' },
  { path: '/data', label: '数据管理中心', icon: 'Coin' },
  { path: '/system', label: '系统管理', icon: 'Setting' },
]
const title = computed(() => (route.meta.title as string) || 'QuantLab Pro')
const statusText = computed(() => store.status === 'delayed' ? '延迟行情'
  : store.status === 'synthetic_demo' ? '模拟数据' : (store.status || '加载中'))
const showLabels = computed(() => !collapsed.value || isMobile.value || drawerOpen.value)

function applyBreakpoint() {
  const w = window.innerWidth
  isMobile.value = w < 768
  isTablet.value = w >= 768 && w < 1024
  if (isMobile.value) { collapsed.value = false }
  else if (isTablet.value && !collapsed.value) { collapsed.value = true }
  if (!isMobile.value) drawerOpen.value = false
}
function toggleNav() {
  if (isMobile.value) drawerOpen.value = !drawerOpen.value
  else collapsed.value = !collapsed.value
}
function closeDrawer() { drawerOpen.value = false }
watch(() => route.path, closeDrawer)
onMounted(() => { applyBreakpoint(); window.addEventListener('resize', applyBreakpoint); store.loadMeta() })
onBeforeUnmount(() => window.removeEventListener('resize', applyBreakpoint))
</script>

<template>
  <div class="shell" :class="{ collapsed, 'drawer-open': drawerOpen, mobile: isMobile }">
    <div v-if="isMobile && drawerOpen" class="drawer-mask" @click="closeDrawer" />
    <aside class="side" :aria-hidden="isMobile && !drawerOpen">
      <div class="brand">
        <span class="logo">Q</span>
        <span v-if="showLabels" class="brand-name">QuantLab Pro</span>
        <span v-if="isMobile && drawerOpen" class="drawer-close" @click="closeDrawer" aria-label="关闭导航">×</span>
      </div>
      <nav class="side-nav">
        <router-link v-for="n in nav" :key="n.path" :to="n.path" class="nav-item"
          :class="{ active: route.path === n.path }" @click="closeDrawer">
          <el-icon><component :is="n.icon" /></el-icon>
          <span v-if="showLabels" class="nav-label">{{ n.label }}</span>
        </router-link>
      </nav>
      <div class="side-foot muted" v-if="showLabels">
        个人研究与求职展示作品<br />非实盘交易系统 · 数据演示版
      </div>
    </aside>
    <div class="main">
      <header class="topbar">
        <button class="nav-toggle" @click="toggleNav" :aria-label="isMobile ? '打开导航' : '切换导航'"
          :aria-expanded="drawerOpen">☰</button>
        <span class="page-title">{{ title }}</span>
        <span class="ticker" v-for="q in store.indices" :key="q.code">
          {{ q.name }} <b :class="q.pct_change >= 0 ? 'up' : 'down'" class="mono">{{ Number(q.price).toFixed(2) }}</b>
          <i :class="q.pct_change >= 0 ? 'up' : 'down'" class="mono">{{ q.pct_change >= 0 ? '+' : '' }}{{ Number(q.pct_change).toFixed(2) }}%</i>
        </span>
        <span class="status-pill" :class="{ bad: !!store.error, sim: store.isSimulated }"
          :title="store.source">
          {{ store.error ? '数据不可用' : statusText }} · {{ store.provider || '数据源' }}
        </span>
      </header>
      <main class="content">
        <DataNotice />
        <slot />
      </main>
      <footer class="foot muted">
        数据来源：{{ store.source || '—' }} ｜ 数据类型：{{ store.dataTypeLabel }} ｜
        时间范围：{{ store.rangeLabel }} ｜ 更新时间：{{ store.updatedAt || '—' }} ｜
        仅用于历史研究，不涉及真实资金交易
      </footer>
    </div>
  </div>
</template>

<style scoped>
.shell { display: flex; height: 100dvh; width: 100%; overflow: hidden; background: var(--bg); }
.side { width: 220px; flex: 0 0 220px; min-width: 0; background: #fff;
  border-right: 1px solid var(--line); display: flex; flex-direction: column;
  transition: width .18s ease, flex-basis .18s ease, transform .22s ease; z-index: 30; }
.shell.collapsed .side { width: 64px; flex-basis: 64px; }
.brand { height: 56px; flex: 0 0 56px; display: flex; align-items: center; gap: 10px;
  padding: 0 16px; font-weight: 700; font-size: 15px; border-bottom: 1px solid var(--line);
  white-space: nowrap; overflow: hidden; color: var(--fg); }
.logo { width: 30px; height: 30px; border-radius: 8px; flex: 0 0 30px;
  background: linear-gradient(135deg, #4a90e8, #1a55b4); display: grid; place-items: center;
  color: #fff; font-size: 15px; }
.brand-name { overflow: hidden; text-overflow: ellipsis; }
.drawer-close { margin-left: auto; font-size: 24px; line-height: 1; color: var(--muted); cursor: pointer; }
.side-nav { padding: 12px 8px; flex: 1; min-height: 0; overflow-y: auto; overflow-x: hidden; }
.nav-item { display: flex; align-items: center; gap: 10px; padding: 10px 12px;
  border-radius: var(--radius-sm); color: var(--fg-2); margin-bottom: 4px;
  font-size: 13px; min-width: 0; overflow: hidden; }
.nav-label { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.nav-item:hover { background: var(--panel-2); color: var(--accent); }
.nav-item.active { background: var(--accent-soft); color: var(--accent-hover); font-weight: 600;
  box-shadow: inset 3px 0 0 var(--accent); }
.side-foot { padding: 14px; border-top: 1px solid var(--line); line-height: 1.7; }

.main { flex: 1 1 auto; min-width: 0; display: flex; flex-direction: column; overflow: hidden; }
.topbar { height: 56px; flex: 0 0 56px; display: flex; align-items: center; gap: 14px;
  padding: 0 16px; border-bottom: 1px solid var(--line); background: #fff;
  overflow: hidden; white-space: nowrap; min-width: 0; }
.nav-toggle { background: #fff; border: 1px solid var(--line); color: var(--fg-2);
  width: 32px; height: 32px; flex: 0 0 32px; border-radius: var(--radius-sm);
  font-size: 16px; line-height: 1; cursor: pointer; }
.nav-toggle:hover { border-color: var(--accent-line); color: var(--accent); }
.page-title { font-weight: 600; font-size: 15px; flex: 0 0 auto; color: var(--fg); }
.ticker { font-size: 12px; color: var(--muted); flex: 0 0 auto; }
.ticker b { margin: 0 4px; } .ticker i { font-style: normal; font-size: 11px; }
.status-pill { margin-left: auto; flex: 0 0 auto; font-size: 11px; color: var(--accent-hover);
  background: var(--accent-soft); border: 1px solid var(--accent-line);
  padding: 4px 10px; border-radius: 20px; max-width: 220px; overflow: hidden;
  text-overflow: ellipsis; }
.status-pill.sim { color: var(--warn); background: var(--warn-soft); border-color: var(--warn-line); }
.status-pill.bad { color: var(--up); background: var(--up-soft); border-color: #f0b8b8; }
.content { flex: 1 1 auto; min-width: 0; min-height: 0; overflow-y: auto; overflow-x: hidden;
  padding: 16px; overscroll-behavior: contain; }
.foot { flex: 0 0 auto; padding: 8px 16px; border-top: 1px solid var(--line);
  background: #fff; font-size: 11px; line-height: 1.6; white-space: normal; }
.drawer-mask { position: fixed; inset: 0; background: rgba(20, 36, 62, .42); z-index: 25; }

/* 平板：侧栏可折叠，桌面全宽 */
@media (min-width: 768px) and (max-width: 1023px) {
  .ticker { display: none; }
  .content { padding: 14px; }
}
/* 手机：侧栏改为抽屉，主内容永远 100% 宽，不与导航重叠 */
@media (max-width: 767px) {
  .side { position: fixed; top: 0; bottom: 0; left: 0; width: 264px; max-width: 84vw;
    flex-basis: auto; transform: translateX(-100%); box-shadow: 6px 0 24px rgba(20, 36, 62, .16);
    z-index: 30; }
  .shell.drawer-open .side { transform: translateX(0); }
  .shell.collapsed .side { width: 264px; }
  .main { width: 100%; flex-basis: 100%; }
  .ticker { display: none; }
  .topbar { padding: 0 12px; gap: 10px; }
  .page-title { font-size: 14px; overflow: hidden; text-overflow: ellipsis; }
  .status-pill { max-width: 110px; font-size: 10px; }
  .content { padding: 12px; }
  .foot { padding: 8px 12px; font-size: 10px; }
}
/* 手机横屏：抽屉宽度收窄，避免遮满屏幕 */
@media (max-width: 900px) and (orientation: landscape) and (max-height: 500px) {
  .side { width: 230px; }
}
</style>
