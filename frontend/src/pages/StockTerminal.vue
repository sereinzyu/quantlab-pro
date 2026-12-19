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
const overlays = computed(() => {
  const closes = bars.value.map(b => b.close)
  const ma = (n: number) => closes.map((_, i) => i < n - 1 ? null : +(closes.slice(i-n+1, i+1).reduce((a,b)=>a+b,0)/n).toFixed(2))
  return { MA5: ma(5), MA20: ma(20) }
})
async function load() {
  loading.value = true; error.value = ''
  try {
    const [b, q] = await Promise.all([api.bars(code.value), api.quote(code.value)])
    bars.value = b.data || []; source.value = b.source || ''
    quote.value = q.ok ? (q.data?.[0] || null) : null
    if (!bars.value.length) error.value = '本地暂无历史日K，可通过数据管理页同步'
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
      <div style="display:flex;gap:12px;align-items:center;flex-wrap:wrap">
        <el-select v-model="code" filterable remote :remote-method="search" :loading="loading"
          placeholder="输入股票代码或名称" style="width:260px" @change="load">
          <el-option v-for="o in options" :key="o.code" :label="`${o.name} ${o.code}`" :value="o.code" />
        </el-select>
        <el-button type="primary" @click="load">查询</el-button>
        <span v-if="quote" class="mono">
          {{ quote.name }} <b :class="quote.pct_change>=0?'up':'down'">{{ quote.price }}</b>
          <i :class="quote.pct_change>=0?'up':'down'"> {{ quote.pct_change>=0?'+':'' }}{{ quote.pct_change }}%</i>
        </span>
        <span class="muted">来源：{{ source || '—' }}</span>
      </div>
    </div>
    <StateBlock :loading="loading" :error="error" :empty="!loading && !error && !bars.length"
      empty-text="暂无历史日K数据">
      <div class="panel">
        <h3 class="panel-title">日K线 + 成交量 + 均线叠加 <span class="muted">Lightweight Charts · 红涨绿跌</span></h3>
        <CandleChart :bars="bars" :overlays="overlays" />
        <p class="muted">共 {{ bars.length }} 个交易日 · 前复权 · 图表可缩放拖动 ·
          分钟行情无授权不开放</p>
      </div>
    </StateBlock>
  </MainLayout>
</template>
