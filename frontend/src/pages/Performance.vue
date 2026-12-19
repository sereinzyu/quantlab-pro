<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import MainLayout from '../layouts/MainLayout.vue'
import StateBlock from '../components/StateBlock.vue'
import EChart from '../components/EChart.vue'
import { api, errorMessage } from '../api/client'
const list = ref<any[]>([]); const runId = ref(''); const data = ref<any>(null)
const loading = ref(false); const error = ref('')
function openReport(fmt: string) { window.open(`/api/analytics/report/${runId.value}?format=${fmt}`) }
async function loadList() { try { list.value = await api.backtests() } catch (e) {} }
async function load() {
  if (!runId.value) return
  loading.value = true; error.value = ''
  try { data.value = await api.performance(runId.value) } catch (e) { error.value = errorMessage(e) }
  finally { loading.value = false }
}
const heatOption = computed(() => {
  const h = data.value?.monthly_heatmap || []
  return { tooltip: { position: 'top' }, grid: { left: 60, right: 20, top: 20, bottom: 40 },
    xAxis: { type: 'category', data: h.map((x: any) => x[0]) },
    yAxis: { type: 'category', data: h.map((x: any) => x[1]) },
    visualMap: { min: -10, max: 10, inRange: { color: ['#21b07a', '#182434', '#f0454b'] } },
    series: [{ type: 'heatmap', data: h.map((x: any) => [x[0], x[1], x[2]]) }] }
})
onMounted(loadList)
</script>
<template>
  <MainLayout>
    <div class="panel" style="margin-bottom:12px;display:flex;gap:12px;align-items:center;flex-wrap:wrap">
      <el-select v-model="runId" placeholder="选择回测运行" style="width:240px" @change="load">
        <el-option v-for="r in list" :key="r.run_id" :label="`${r.run_id} ${r.strategy}`" :value="r.run_id" />
      </el-select>
      <el-button @click="load" :disabled="!runId">查看绩效报告</el-button>
      <span class="muted">QuantStats 指标口径 + 自定义分析；支持 CSV / HTML 报告导出</span>
    </div>
    <StateBlock :loading="loading" :error="error" :empty="!data" empty-text="请选择一个回测运行">
      <div class="grid grid-4">
        <div class="panel" v-for="(v,k) in data.metrics" :key="k"><div class="muted">{{ k }}</div>
          <div class="mono" style="font-size:20px;margin-top:6px">{{ v }}</div></div>
      </div>
      <div class="grid grid-2" style="margin-top:12px">
        <div class="panel"><h3 class="panel-title">月度收益热力图</h3><EChart :option="heatOption" height="280px" /></div>
        <div class="panel"><h3 class="panel-title">交易明细</h3>
          <el-table :data="data.trades || []" size="small" max-height="280">
            <el-table-column prop="date" label="日期" /><el-table-column prop="side" label="方向" />
            <el-table-column prop="price" label="价格" /><el-table-column prop="shares" label="股数" />
            <el-table-column prop="fee" label="费用" /></el-table>
        </div>
      </div>
      <div class="panel" style="margin-top:12px"><h3 class="panel-title">报告导出</h3>
        <el-button @click="openReport('csv')">导出 CSV</el-button>
        <el-button @click="openReport('html')">导出 HTML 报告</el-button>
      </div>
    </StateBlock>
  </MainLayout>
</template>
