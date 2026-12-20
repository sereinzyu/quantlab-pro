<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import MainLayout from '../layouts/MainLayout.vue'
import KpiCard from '../components/KpiCard.vue'
import StateBlock from '../components/StateBlock.vue'
import EChart from '../components/EChart.vue'
import { api, errorMessage } from '../api/client'
const indices = ref<any[]>([]); const unavailable = ref<Record<string, string>>({})
const loading = ref(true); const error = ref(''); const source = ref('')
const dataType = ref(''); const isSim = ref(false)
const amountOption = computed(() => ({
  tooltip: { trigger: 'axis', valueFormatter: (v: any) => `${v} 亿元` },
  xAxis: { type: 'category', data: indices.value.map(i => i.name) },
  yAxis: { type: 'value', name: '成交额(亿元)' },
  series: [{ type: 'bar', data: indices.value.map(i => +(i.amount / 1e8).toFixed(2)),
    itemStyle: { color: '#2768d2', borderRadius: [4, 4, 0, 0] } }],
  grid: { left: 60, right: 20, top: 30, bottom: 40 },
}))
onMounted(async () => {
  try {
    const d = await api.overview()
    indices.value = (d.data?.indices || []); unavailable.value = d.data?.unavailable_metrics || {}
    source.value = d.source; dataType.value = d.data_type || ''
    isSim.value = d.data_type === 'simulated_ohlcv'
    if (!d.ok) error.value = d.reason || '行情不可用'
  } catch (e) { error.value = errorMessage(e) } finally { loading.value = false }
})
</script>
<template>
  <MainLayout>
    <StateBlock :loading="loading" :error="error">
      <div class="grid grid-4">
        <KpiCard v-for="q in indices" :key="q.code" :label="q.name" :value="Number(q.price).toFixed(2)"
          :delta="q.pct_change" :hint="`成交额 ${(q.amount/1e8).toFixed(0)} 亿元`" />
      </div>
      <div class="grid grid-2" style="margin-top:12px">
        <div class="panel"><h3 class="panel-title">指数成交额对比 <span class="muted">来自当前数据源快照</span></h3>
          <EChart :option="amountOption" height="260px" /></div>
        <div class="panel"><h3 class="panel-title">不可用指标 <span class="muted">明确披露，不做推断</span></h3>
          <div class="table-wrap"><el-table :data="Object.entries(unavailable).map(([k,v]) => ({ k, v }))" size="small">
            <el-table-column prop="k" label="指标" width="190" />
            <el-table-column prop="v" label="状态与原因" />
          </el-table></div>
        </div>
      </div>
      <div class="panel" style="margin-top:12px">
        <h3 class="panel-title">数据来源与授权说明</h3>
        <p class="muted" style="line-height:1.8;margin:0">
          来源：{{ source }}。数据类型：{{ dataType || '—' }}。
          <template v-if="isSim">公网演示使用固定随机种子生成的<b>模拟 OHLCV 数据集</b>，
            价格、成交量、指数点位均为算法生成，不代表任何真实证券；</template>
          研究标的池非全市场股票列表，未取得书面再分发授权的真实行情不会自动发布到公网。
          所有页面统一标注来源、数据类型、时间范围与更新时间，详见 /api/data/manifest 与 docs/data-sources.md。
        </p>
      </div>
    </StateBlock>
  </MainLayout>
</template>
