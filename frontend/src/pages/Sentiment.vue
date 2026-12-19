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
  series: [{ type: 'bar', data: d.value?.distribution?.map((x:any)=>x[1]) || [], itemStyle: { color: '#4a9eff' } }],
}))
onMounted(async () => {
  try { d.value = await api.sentiment() } catch (e) { error.value = errorMessage(e) } finally { loading.value = false }
})
</script>
<template>
  <MainLayout>
    <StateBlock :loading="loading" :error="error">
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
          <p class="muted" v-for="(v,k) in (d?.unavailable || {})" :key="k" style="color:#ffb4b4">{{ k }}：{{ v }}</p>
        </div>
      </div>
    </StateBlock>
  </MainLayout>
</template>
