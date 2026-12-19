<script setup lang="ts">
import { onMounted, ref } from 'vue'
import MainLayout from '../layouts/MainLayout.vue'
import StateBlock from '../components/StateBlock.vue'
import EChart from '../components/EChart.vue'
import { api, errorMessage } from '../api/client'
const form = ref({ code: '600519', strategy: 'ma_cross', start: '2024-01-01', end: '2026-12-31',
  fast: 5, slow: 20, initial_capital: 1000000, fee_rate: 0.0003, tax_rate: 0.001, slippage: 0.001 })
const result = ref<any>(null); const loading = ref(false); const error = ref('')
const history = ref<any[]>([])
async function run() {
  loading.value = true; error.value = ''; result.value = null
  try { result.value = await api.backtest(form.value); history.value = await api.backtests() }
  catch (e) { error.value = errorMessage(e) } finally { loading.value = false }
}
const curveOption = () => ({
  tooltip: { trigger: 'axis' },
  xAxis: { type: 'category', data: (result.value?.equity_curve || []).map((p: any) => p.date) },
  yAxis: { type: 'value', scale: true },
  series: [{ name: '策略净值', type: 'line', showSymbol: false, lineWidth: 2,
    data: (result.value?.equity_curve || []).map((p: any) => p.equity), itemStyle: { color: '#4a9eff' } }],
  grid: { left: 70, right: 20, top: 30, bottom: 40 }, dataZoom: [{ type: 'inside' }],
})
onMounted(async () => { try { history.value = await api.backtests() } catch (e) {} })
</script>
<template>
  <MainLayout>
    <div class="grid grid-2">
      <div class="panel">
        <h3 class="panel-title">历史策略回测 <span class="muted">仅历史模拟，不连接真实交易账户</span></h3>
        <el-form label-width="120px" size="small">
          <el-form-item label="研究标的"><el-input v-model="form.code" /></el-form-item>
          <el-form-item label="策略"><el-select v-model="form.strategy">
            <el-option label="双均线交叉" value="ma_cross" /><el-option label="RSI 策略" value="rsi" />
            <el-option label="布林带策略" value="boll" /></el-select></el-form-item>
          <el-form-item label="历史区间"><el-input v-model="form.start" style="width:130px" />
            <span style="margin:0 6px">至</span><el-input v-model="form.end" style="width:130px" /></el-form-item>
          <el-form-item label="快线/慢线"><el-input-number v-model="form.fast" :min="2" :max="60" />
            <span style="margin:0 8px">/</span><el-input-number v-model="form.slow" :min="5" :max="250" /></el-form-item>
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
            <el-descriptions :column="2" border size="small">
              <el-descriptions-item v-for="(v,k) in result.metrics" :key="k" :label="String(k)">{{ v }}</el-descriptions-item>
            </el-descriptions>
            <div v-if="result.no_trade_reason" style="margin-top:10px;color:#ffb4b4">{{ result.no_trade_reason }}</div>
            <div v-if="result.disclosures?.length" style="margin-top:10px">
              <p class="muted" v-for="(d,i) in result.disclosures" :key="i">· {{ d }}</p>
            </div>
          </div>
          <div class="panel" style="margin-top:12px"><h3 class="panel-title">资金曲线</h3>
            <EChart :option="curveOption()" height="260px" /></div>
        </StateBlock>
      </div>
    </div>
    <div class="panel" style="margin-top:12px"><h3 class="panel-title">历史回测记录（对比参数结果）</h3>
      <StateBlock :empty="!history.length" empty-text="暂无回测记录" note="运行回测后保存在 DuckDB">
        <el-table :data="history" size="small"><el-table-column prop="run_id" label="运行ID" width="140" />
          <el-table-column prop="code" label="标的" width="90" /><el-table-column prop="strategy" label="策略" width="120" />
          <el-table-column prop="total_return" label="总收益" /><el-table-column prop="sharpe" label="夏普" />
          <el-table-column prop="max_drawdown" label="最大回撤" /><el-table-column prop="created_at" label="时间" />
        </el-table>
      </StateBlock>
    </div>
  </MainLayout>
</template>
