<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import MainLayout from '../layouts/MainLayout.vue'
import StateBlock from '../components/StateBlock.vue'
import EChart from '../components/EChart.vue'
import { api, errorMessage } from '../api/client'
const router = useRouter()
const form = ref({ code: '600519', strategy: 'ma_cross', start: '2024-01-01', end: '2026-12-31',
  fast: 5, slow: 20, initial_capital: 1000000, fee_rate: 0.0003, tax_rate: 0.001, slippage: 0.001 })
const result = ref<any>(null); const loading = ref(false); const error = ref('')
const history = ref<any[]>([]); const isMobile = ref(false)
function onResize() { isMobile.value = window.innerWidth < 768 }
async function run() {
  loading.value = true; error.value = ''; result.value = null
  try { result.value = await api.backtest(form.value); history.value = await api.backtests() }
  catch (e) { error.value = errorMessage(e) } finally { loading.value = false }
}
function goPerformance() {
  if (result.value?.run_id) router.push({ path: '/performance', query: { run: result.value.run_id } })
}
const curveOption = () => ({
  tooltip: { trigger: 'axis' },
  xAxis: { type: 'category', data: (result.value?.equity_curve || []).map((p: any) => p.date) },
  yAxis: { type: 'value', scale: true },
  series: [{ name: '策略净值', type: 'line', showSymbol: false, lineWidth: 2,
    data: (result.value?.equity_curve || []).map((p: any) => p.equity),
    itemStyle: { color: '#2768d2' }, areaStyle: { color: 'rgba(39,104,210,.08)' } }],
  grid: { left: 70, right: 20, top: 30, bottom: 40 }, dataZoom: [{ type: 'inside' }],
})
onMounted(async () => {
  onResize(); window.addEventListener('resize', onResize)
  try { history.value = await api.backtests() } catch (e) { /* 空态由 StateBlock 展示 */ }
})
onBeforeUnmount(() => window.removeEventListener('resize', onResize))
</script>
<template>
  <MainLayout>
    <div class="grid grid-2">
      <div class="panel">
        <h3 class="panel-title">历史策略回测 <span class="muted">仅历史模拟，不连接真实交易账户</span></h3>
        <el-form :label-position="isMobile ? 'top' : 'right'" label-width="120px" size="small" class="bt-form">
          <el-form-item label="研究标的"><el-input v-model="form.code" /></el-form-item>
          <el-form-item label="策略"><el-select v-model="form.strategy">
            <el-option label="双均线交叉" value="ma_cross" /><el-option label="RSI 策略" value="rsi" />
            <el-option label="布林带策略" value="boll" /></el-select></el-form-item>
          <el-form-item label="历史区间" class="inline-item">
            <el-input v-model="form.start" style="width:130px;max-width:45%" />
            <span style="margin:0 6px">至</span><el-input v-model="form.end" style="width:130px;max-width:45%" />
          </el-form-item>
          <el-form-item label="快线/慢线" class="inline-item">
            <el-input-number v-model="form.fast" :min="2" :max="60" />
            <span style="margin:0 8px">/</span><el-input-number v-model="form.slow" :min="5" :max="250" />
          </el-form-item>
          <el-form-item label="虚拟初始资金"><el-input-number v-model="form.initial_capital" :min="10000" :step="10000" /></el-form-item>
          <el-form-item label="佣金费率"><el-input-number v-model="form.fee_rate" :step="0.0001" :precision="4" /></el-form-item>
          <el-form-item label="印花税率"><el-input-number v-model="form.tax_rate" :step="0.0001" :precision="4" /></el-form-item>
          <el-form-item label="滑点"><el-input-number v-model="form.slippage" :step="0.0001" :precision="4" /></el-form-item>
          <el-form-item><el-button type="primary" :loading="loading" @click="run">运行回测</el-button></el-form-item>
        </el-form>
      </div>
      <div>
        <StateBlock :loading="loading" :error="error" :empty="!result" empty-text="设置参数后点击运行回测">
          <div class="panel"><h3 class="panel-title">回测结果 <span class="muted">{{ result?.run_id }}</span></h3>
            <el-descriptions :column="isMobile ? 1 : 2" border size="small">
              <el-descriptions-item v-for="(v,k) in result.metrics" :key="k" :label="String(k)">{{ v }}</el-descriptions-item>
            </el-descriptions>
            <div v-if="result.no_trade_reason" class="notice" style="margin-top:10px">{{ result.no_trade_reason }}</div>
            <div v-if="result.disclosures?.length" style="margin-top:10px">
              <p class="muted" v-for="(d,i) in result.disclosures" :key="i" style="margin:0 0 4px">· {{ d }}</p>
            </div>
            <div class="stack" style="margin-top:10px">
              <span class="tag-sim" v-if="result.data_type === 'simulated_ohlcv'">模拟数据回测</span>
              <el-button size="small" @click="goPerformance">查看绩效报告 / 交易明细</el-button>
            </div>
          </div>
          <div class="panel" style="margin-top:12px"><h3 class="panel-title">资金曲线</h3>
            <EChart :option="curveOption()" height="260px" /></div>
        </StateBlock>
      </div>
    </div>
    <div class="panel" style="margin-top:12px"><h3 class="panel-title">历史回测记录（对比参数结果）</h3>
      <StateBlock :empty="!history.length" empty-text="暂无回测记录" note="运行回测后保存在 DuckDB">
        <div class="table-wrap"><el-table :data="history" size="small"><el-table-column prop="run_id" label="运行ID" width="140" />
          <el-table-column prop="code" label="标的" width="90" /><el-table-column prop="strategy" label="策略" width="120" />
          <el-table-column prop="total_return" label="总收益" /><el-table-column prop="sharpe" label="夏普" />
          <el-table-column prop="max_drawdown" label="最大回撤" /><el-table-column prop="created_at" label="时间" />
        </el-table></div>
      </StateBlock>
    </div>
  </MainLayout>
</template>
<style scoped>
.inline-item :deep(.el-form-item__content) { display: flex; flex-wrap: wrap; align-items: center; gap: 4px; }
.bt-form :deep(.el-input-number) { width: 140px; max-width: 100%; }
@media (max-width: 767px) {
  .bt-form :deep(.el-form-item__label) { padding-bottom: 2px; }
}
</style>
