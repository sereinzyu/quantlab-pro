<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import MainLayout from '../layouts/MainLayout.vue'
import CandleChart from '../components/CandleChart.vue'
import StateBlock from '../components/StateBlock.vue'
import { api, errorMessage } from '../api/client'
import type { Bar, SearchResult } from '../types'

const code = ref('600519'); const options = ref<SearchResult[]>([])
const bars = ref<Bar[]>([]); const quote = ref<any>(null)
const loading = ref(false); const error = ref(''); const source = ref('')
const adjust = ref('qfq'); const range = ref('all'); const overlay = ref('ma')
const meta = ref<any>({})
const RANGES = [
  { key: '1y', label: '近 1 年', start: '2026-01-01' },
  { key: '2y', label: '近 2 年', start: '2025-01-01' },
  { key: 'all', label: '全部区间', start: '2023-01-01' },
]
const overlays = computed(() => {
  if (overlay.value !== 'ma') return {}
  const closes = bars.value.map(b => b.close)
  const ma = (n: number) => closes.map((_, i) => i < n - 1 ? null
    : +(closes.slice(i - n + 1, i + 1).reduce((a, b) => a + b, 0) / n).toFixed(2))
  return { MA5: ma(5), MA20: ma(20) }
})
async function load() {
  loading.value = true; error.value = ''
  const start = RANGES.find(r => r.key === range.value)?.start || '2023-01-01'
  try {
    const [b, q] = await Promise.all([
      api.bars(code.value, start, '2026-12-31', adjust.value), api.quote(code.value)])
    bars.value = b.data || []; source.value = b.source || ''
    meta.value = b
    quote.value = q.ok ? (q.data?.[0] || null) : null
    if (!bars.value.length) error.value = '该区间暂无历史日K，可切换区间或同步数据'
  } catch (e) { error.value = errorMessage(e) } finally { loading.value = false }
}
async function search(q: string) {
  if (!q) { options.value = []; return }
  try { options.value = await api.search(q) } catch { options.value = [] }
}
function pick(item: any) { code.value = item.code; load() }
onMounted(load)
</script>
<template>
  <MainLayout>
    <div class="panel" style="margin-bottom:12px">
      <div class="stack">
        <el-select v-model="code" filterable remote :remote-method="search" :loading="loading"
          placeholder="输入股票代码或名称" style="width:230px;max-width:100%" @change="load">
          <el-option v-for="o in options" :key="o.code" :label="`${o.name} ${o.code}`" :value="o.code" />
        </el-select>
        <el-button type="primary" @click="load">查询</el-button>
        <el-select v-model="range" style="width:130px" @change="load">
          <el-option v-for="r in RANGES" :key="r.key" :label="r.label" :value="r.key" />
        </el-select>
        <el-select v-model="adjust" style="width:120px" @change="load">
          <el-option label="前复权" value="qfq" /><el-option label="后复权" value="hfq" />
          <el-option label="不复权" value="none" />
        </el-select>
        <el-select v-model="overlay" style="width:130px">
          <el-option label="均线 MA5/20" value="ma" /><el-option label="不叠加" value="none" />
        </el-select>
        <span v-if="quote" class="mono quote-inline">
          {{ quote.name }} <b :class="quote.pct_change>=0?'up':'down'">{{ quote.price }}</b>
          <i :class="quote.pct_change>=0?'up':'down'"> {{ quote.pct_change>=0?'+':'' }}{{ quote.pct_change }}%</i>
        </span>
      </div>
      <p class="muted" style="margin:10px 0 0;line-height:1.7">
        来源：{{ source || '—' }} ｜ 数据类型：{{ meta.data_type || '—' }} ｜
        时间范围：{{ meta.date_range?.start || '—' }} ~ {{ meta.date_range?.end || '—' }} ｜
        更新时间：{{ meta.updated_at || '—' }}
      </p>
    </div>
    <StateBlock :loading="loading" :error="error" :empty="!loading && !error && !bars.length"
      empty-text="暂无历史日K数据">
      <div class="panel">
        <h3 class="panel-title">日K线 + 成交量 + 均线叠加
          <span class="muted">Lightweight Charts · 红涨绿跌 · 图表随容器宽度自适应</span></h3>
        <CandleChart :bars="bars" :overlays="overlays" />
        <p class="muted" style="margin:8px 0 0">共 {{ bars.length }} 个交易日 · 复权方式 {{ adjust }} ·
          图表可缩放拖动 · 分钟行情无授权不开放</p>
      </div>
    </StateBlock>
  </MainLayout>
</template>
<style scoped>
.quote-inline { font-size: 13px; }
.quote-inline b { margin: 0 4px; }
.quote-inline i { font-style: normal; }
.stack > * { flex: 0 0 auto; }
@media (max-width: 767px) {
  .stack { gap: 8px; }
  .stack > * { flex: 1 1 140px; min-width: 0; }
  .stack .el-button { flex: 1 1 100%; }
}
</style>
