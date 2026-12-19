<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { useMarketStore } from '../stores/market'
const store = useMarketStore()
const route = useRoute()
const collapsed = ref(false)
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
const statusText = computed(() => store.status === 'delayed' ? '延迟行情' : store.status || '加载中')
onMounted(() => store.loadIndices())
</script>
<template>
  <div class="shell" :class="{ collapsed }">
    <aside class="side">
      <div class="brand"><span class="logo">Q</span><span v-if="!collapsed">QuantLab Pro</span></div>
      <nav>
        <router-link v-for="n in nav" :key="n.path" :to="n.path" class="nav-item"
          :class="{ active: route.path === n.path }">
          <el-icon><component :is="n.icon" /></el-icon><span v-if="!collapsed">{{ n.label }}</span>
        </router-link>
      </nav>
      <div class="side-foot muted" v-if="!collapsed">个人研究与求职展示作品<br>非实盘交易系统</div>
    </aside>
    <div class="main">
      <header class="topbar">
        <button class="collapse" @click="collapsed = !collapsed" aria-label="切换导航">☰</button>
        <span class="page-title">{{ title }}</span>
        <span class="ticker" v-for="q in store.indices" :key="q.code">
          {{ q.name }} <b :class="q.pct_change >= 0 ? 'up' : 'down'" class="mono">{{ q.price.toFixed(2) }}</b>
          <i :class="q.pct_change >= 0 ? 'up' : 'down'" class="mono">{{ q.pct_change >= 0 ? '+' : '' }}{{ q.pct_change.toFixed(2) }}%</i>
        </span>
        <span class="status-pill" :class="{ bad: !!store.error }" :title="store.source">
          {{ store.error ? '行情不可用' : statusText }} · {{ store.provider || '数据源' }}
        </span>
      </header>
      <main class="content"><slot /></main>
      <footer class="foot muted">
        数据来源：{{ store.source || '—' }} ｜ 更新时间：{{ store.updatedAt || '—' }} ｜
        行情状态：{{ statusText }} ｜ 仅用于历史研究，不涉及真实资金交易
      </footer>
    </div>
  </div>
</template>
<style scoped>
.shell { display: flex; height: 100%; }
.side { width: 210px; flex: 0 0 210px; background: #0f1826; border-right: 1px solid var(--line);
  display: flex; flex-direction: column; transition: width .15s, flex-basis .15s; }
.shell.collapsed .side { width: 60px; flex-basis: 60px; }
.brand { height: 56px; display: flex; align-items: center; gap: 10px; padding: 0 16px;
  font-weight: 700; font-size: 15px; border-bottom: 1px solid var(--line); white-space: nowrap; }
.logo { width: 28px; height: 28px; border-radius: 6px; background: linear-gradient(135deg,#4a9eff,#1d5fb8);
  display: grid; place-items: center; color: #fff; flex: 0 0 28px; }
nav { padding: 12px 8px; flex: 1; }
.nav-item { display: flex; align-items: center; gap: 10px; padding: 10px 12px; border-radius: 6px;
  color: var(--muted); margin-bottom: 4px; white-space: nowrap; font-size: 13px; }
.nav-item:hover { background: var(--panel-2); color: var(--fg); }
.nav-item.active { background: #1b3354; color: #8dc3ff; }
.side-foot { padding: 14px; border-top: 1px solid var(--line); line-height: 1.7; }
.main { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.topbar { height: 56px; flex: 0 0 56px; display: flex; align-items: center; gap: 16px;
  padding: 0 18px; border-bottom: 1px solid var(--line); background: #0f1826; overflow-x: auto; white-space: nowrap; }
.page-title { font-weight: 600; font-size: 15px; }
.collapse { background: none; border: 0; color: var(--muted); font-size: 18px; cursor: pointer; }
.ticker { font-size: 12px; color: var(--muted); }
.ticker b { margin: 0 4px; } .ticker i { font-style: normal; font-size: 11px; }
.status-pill { margin-left: auto; font-size: 11px; color: #8dc3ff; background: #16283f;
  border: 1px solid #24456e; padding: 4px 10px; border-radius: 12px; }
.status-pill.bad { color: #ffb4b4; background: #3a1c22; border-color: #6b2b32; }
.content { flex: 1; overflow: auto; padding: 18px; }
.foot { flex: 0 0 auto; padding: 8px 18px; border-top: 1px solid var(--line); font-size: 11px; }
@media (max-width: 760px) {
  .side { width: 60px; flex-basis: 60px; } .shell.collapsed .side { width: 0; flex-basis: 0; overflow: hidden; }
  .ticker { display: none; } .content { padding: 12px; }
}
</style>
