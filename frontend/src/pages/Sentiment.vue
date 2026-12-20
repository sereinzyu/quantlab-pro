<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import MainLayout from '../layouts/MainLayout.vue'
import StateBlock from '../components/StateBlock.vue'
import EChart from '../components/EChart.vue'
import { api, errorMessage } from '../api/client'
const d = ref<any>(null); const loading = ref(true); const error = ref('')
const distOption = computed(() => ({
  tooltip: { trigger: 'axis' }, xAxis: { type: 'category', data: d.value?.distribution?.map((x:any)=>x[0]) || [] },
  yAxis: { type: 'value' }, grid: { left: 50, right: 20, top: 20, bottom: 30 },
  series: [{ type: 'bar', data: d.value?.distribution?.map((x:any)=>x[1]) || [], itemStyle: { color: '#2768d2' } }],
}))
onMounted(async () => {
  try { d.value = await api.sentiment() } catch (e) { error.value = errorMessage(e) } finally { loading.value = false }
})
</script>
<template>
  <MainLayout>
    <StateBlock :loading="loading" :error="error">
      <div class="notice" v-if="d?.data_type === 'simulated_ohlcv'" style="margin-bottom:12px">
        以下统计基于<b>模拟数据集</b>的研究标的池快照，不代表真实市场情绪；全市场统计类指标明确标注为不可用。
      </div>
      <div class="grid grid-4">
        <div class="panel" v-for="(v,k) in (d?.metrics || {})" :key="k">
          <div class="muted">{{ k }}</div><div class="mono" style="font-size:20px;margin-top:6px">{{ v }}</div>
        </div>
      </div>
      <div class="grid grid-2" style="margin-top:12px">
        <div class="panel"><h3 class="panel-title">研究标的池涨跌分布 <span class="muted">有明确计算口径</span></h3>
          <EChart :option="distOption" height="260px" /></div>
        <div class="panel"><h3 class="panel-title">计算口径与不可用项</h3>
          <p class="muted" v-for="(v,k) in (d?.methodology || {})" :key="k" style="line-height:1.7;margin:0 0 6px">
            <b>{{ k }}</b>：{{ v }}</p>
          <p class="muted" v-for="(v,k) in (d?.unavailable || {})" :key="k" style="color:var(--up)">{{ k }}：{{ v }}</p>
        </div>
      </div>
      <div class="panel" style="margin-top:12px"><h3 class="panel-title">数据标注</h3>
        <p class="muted" style="line-height:1.8;margin:0">
          来源：{{ d?.source || '—' }} ｜ 数据类型：{{ d?.data_type || '—' }} ｜
          时间范围：{{ d?.date_range?.start || '—' }} ~ {{ d?.date_range?.end || '—' }} ｜
          更新时间：{{ d?.updated_at || '—' }} ｜ 样本数：{{ d?.sample_size || 0 }}<br />{{ d?.note || '' }}
        </p>
      </div>
    </StateBlock>
  </MainLayout>
</template>
