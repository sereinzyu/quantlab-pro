<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import MainLayout from '../layouts/MainLayout.vue'
import EChart from '../components/EChart.vue'
import StateBlock from '../components/StateBlock.vue'
import { api, errorMessage } from '../api/client'
const code = ref('600519'); const name = ref('MACD'); const period = ref(14)
const series = ref<any>(null); const loading = ref(false); const error = ref('')
const names = ['MA','EMA','MACD','RSI','BOLL','KDJ','ATR','ADX','OBV','CDLDOJI']
async function load() {
  loading.value = true; error.value = ''; series.value = null
  try { series.value = await api.indicators(code.value, name.value, { period: period.value }) }
  catch (e) { error.value = errorMessage(e) } finally { loading.value = false }
}
const option = computed(() => {
  const s = series.value
  if (!s?.dates) return {}
  const out: any[] = []
  for (const k of Object.keys(s).filter(k => k !== 'dates' && Array.isArray(s[k])))
    out.push({ name: k, type: 'line', data: s[k], showSymbol: false, lineWidth: 1 })
  return { tooltip: { trigger: 'axis' }, legend: { textStyle: { color: '#8ba0bd' } },
    xAxis: { type: 'category', data: s.dates }, yAxis: { type: 'value', scale: true },
    series: out, grid: { left: 55, right: 20, top: 40, bottom: 40 }, dataZoom: [{ type: 'inside' }] }
})
onMounted(load)
</script>
<template>
  <MainLayout>
    <div class="panel" style="margin-bottom:12px;display:flex;gap:12px;flex-wrap:wrap;align-items:center">
      <el-input v-model="code" style="width:150px" placeholder="股票代码" />
      <el-select v-model="name" style="width:150px">
        <el-option v-for="n in names" :key="n" :label="n" :value="n" />
      </el-select>
      <el-input-number v-model="period" :min="2" :max="200" style="width:140px" />
      <el-button type="primary" @click="load">计算指标</el-button>
      <span class="muted">趋势 / 动量 / 波动率 / 成交量 / K线形态</span>
    </div>
    <StateBlock :loading="loading" :error="error" :empty="!series?.dates" empty-text="请先同步历史日K数据">
      <div class="panel"><h3 class="panel-title">{{ name }} 历史曲线</h3><EChart :option="option" height="380px" /></div>
    </StateBlock>
  </MainLayout>
</template>
