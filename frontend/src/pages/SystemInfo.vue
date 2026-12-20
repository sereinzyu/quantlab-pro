<script setup lang="ts">
import { onMounted, ref } from 'vue'
import MainLayout from '../layouts/MainLayout.vue'
import StateBlock from '../components/StateBlock.vue'
import { api, errorMessage } from '../api/client'
const info = ref<any>(null); const providers = ref<any>(null); const loading = ref(true); const error = ref('')
onMounted(async () => {
  try { [info.value, providers.value] = await Promise.all([api.systemInfo(), api.providers()]) }
  catch (e) { error.value = errorMessage(e) } finally { loading.value = false }
})
</script>
<template>
  <MainLayout>
    <StateBlock :loading="loading" :error="error" :empty="!info">
      <div class="grid grid-2">
        <div class="panel"><h3 class="panel-title">运行状态</h3>
          <el-descriptions :column="1" border size="small">
            <el-descriptions-item v-for="(v,k) in info" :key="k" :label="String(k)">{{ JSON.stringify(v) }}</el-descriptions-item>
          </el-descriptions></div>
        <div class="panel"><h3 class="panel-title">数据源适配层</h3>
          <div class="table-wrap"><el-table :data="providers?.providers || []" size="small">
            <el-table-column prop="name" label="名称" /><el-table-column prop="active" label="当前启用" />
            <el-table-column prop="license_note" label="授权说明" /></el-table></div>
          <p class="muted" style="margin-top:12px">API 文档：
            <a href="/docs" target="_blank" style="color:#2768d2">/docs</a> ·
            <a href="/openapi.json" target="_blank" style="color:#2768d2">/openapi.json</a></p>
          <p class="muted" style="line-height:1.8">管理接口不对匿名访问开放；限流 60 次/分钟/IP；异常统一结构化返回。<br />
            数据清单：<a href="/api/data/manifest" target="_blank">/api/data/manifest</a><br />
            隔离规则：{{ providers?.isolation?.rule || '—' }}<br />
            公网库：{{ providers?.isolation?.public_db || '—' }} ｜ 本地研究库：{{ providers?.isolation?.local_research_db || '—' }}</p>
        </div>
      </div>
    </StateBlock>
  </MainLayout>
</template>
