<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import MainLayout from '../layouts/MainLayout.vue'
import EChart from '../components/EChart.vue'
import StateBlock from '../components/StateBlock.vue'
import { api, errorMessage } from '../api/client'
const code = ref('600519'); const name = ref('MACD'); const period = ref(14)
const series = ref<any>(null); const loading = ref(false); const error = ref('')
const names = ['MA','EMA','MACD','RSI','BOLL','KDJ','ATR','ADX','OBV','CDLDOJI']
const PALETTE = ['#2768d2', '#e0932f', '#0f9d63', '#8b5cf6', '#d92b2b']
async function load() {
  loading.value = true; error.value = ''; series.value = null
  try { series.value = await api.indicators(code.value, name.value,
    { period: period.value, start: '2023-01-01', end: '2026-12-31' }) }
  catch (e) { error.value = errorMessage(e) } finally { loading.value = false }
}
const option = computed(() => {
  const s = series.value
  if (!s?.dates) return {}
  const out: any[] = []
  for (const [i, k] of Object.keys(s).filter(k => k !== 'dates' && Array.isArray(s[k])).entries())
    out.push({ name: k, type: 'line', data: s[k], showSymbol: false, lineWidth: 1.6,
      itemStyle: { color: PALETTE[i % PALETTE.length] }, connectNulls: false })
  return { tooltip: { trigger: 'axis' }, legend: { top: 0 },
    xAxis: { type: 'category', data: s.dates }, yAxis: { type: 'value', scale: true },
    series: out, grid: { left: 55, right: 20, top: 40, bottom: 40 },
    dataZoom: [{ type: 'inside' }, { type: 'slider', height: 16, bottom: 6,
      borderColor: '#dde5f0', fillerColor: 'rgba(39,104,210,.12)' }] }
})
onMounted(load)
</script>
<template>
  <MainLayout>
    <div class="panel" style="margin-bottom:12px">
      <div class="stack">
        <el-input v-model="code" style="width:150px" placeholder="股票代码" />
        <el-select v-model="name" style="width:150px">
          <el-option v-for="n in names" :key="n" :label="n" :value="n" />
        </el-select>
        <el-input-number v-model="period" :min="2" :max="200" style="width:140px" />
        <el-button type="primary" @click="load">计算指标</el-button>
        <span class="muted">趋势 / 动量 / 波动率 / 成交量 / K线形态 · 参数可调</span>
      </div>
    </div>
    <StateBlock :loading="loading" :error="error" :empty="!series?.dates" empty-text="请先同步历史日K数据">
      <div class="panel"><h3 class="panel-title">{{ name }} 历史曲线
        <span class="muted">计算引擎 {{ series.engine }} · {{ series.dates?.length }} 个交易日</span></h3>
        <EChart :option="option" height="380px" />
        <p class="muted" style="margin:8px 0 0">NaN 以空值表示、不以 0 填充；指标输入来自当前数据源的历史 OHLCV。</p>
      </div>
    </StateBlock>
  </MainLayout>
</template>
<style scoped>
.stack > * { flex: 0 0 auto; }
@media (max-width: 767px) {
  .stack > * { flex: 1 1 140px; min-width: 0; }
  .stack .el-button { flex: 1 1 100%; }
}
</style>
