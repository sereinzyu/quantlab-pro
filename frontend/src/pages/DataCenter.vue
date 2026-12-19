<script setup lang="ts">
import { onMounted, ref } from 'vue'
import MainLayout from '../layouts/MainLayout.vue'
import StateBlock from '../components/StateBlock.vue'
import { api, errorMessage } from '../api/client'
const d = ref<any>(null); const loading = ref(true); const error = ref('')
onMounted(async () => {
  try { d.value = await api.dataStatus() } catch (e) { error.value = errorMessage(e) } finally { loading.value = false }
})
</script>
<template>
  <MainLayout>
    <StateBlock :loading="loading" :error="error" :empty="!d">
      <div class="grid grid-4">
        <div class="panel"><div class="muted">数据源健康</div><div style="font-size:18px;margin-top:6px">
          {{ d.provider_health?.name }} · {{ d.provider_health?.available ? '可用' : '不可用' }}</div></div>
        <div class="panel"><div class="muted">日K行数</div><div class="mono" style="font-size:18px;margin-top:6px">{{ d.coverage?.bar_rows }}</div></div>
        <div class="panel"><div class="muted">覆盖标的</div><div class="mono" style="font-size:18px;margin-top:6px">{{ d.coverage?.symbols }}</div></div>
        <div class="panel"><div class="muted">数据质量异常</div><div class="mono" style="font-size:18px;margin-top:6px">{{ d.quality_issues }}</div></div>
      </div>
      <div class="grid grid-2" style="margin-top:12px">
        <div class="panel"><h3 class="panel-title">数据源能力（不可用项禁止伪造）</h3>
          <el-table :data="Object.entries(d.provider?.capabilities || {}).map(([k,v])=>({k,v:String(v)}))" size="small" max-height="300">
            <el-table-column prop="k" label="能力" /><el-table-column prop="v" label="是否支持" /></el-table></div>
        <div class="panel"><h3 class="panel-title">最近同步 / 失败原因 / 重试记录</h3>
          <el-table :data="d.recent_syncs || []" size="small" max-height="300">
            <el-table-column prop="task" label="任务" /><el-table-column prop="status" label="状态" />
            <el-table-column prop="rows_written" label="行数" /><el-table-column prop="attempt" label="重试" />
            <el-table-column prop="reason" label="失败原因" /><el-table-column prop="finished_at" label="时间" />
          </el-table></div>
      </div>
      <div class="panel" style="margin-top:12px"><h3 class="panel-title">管理操作</h3>
        <p class="muted">同步接口需 X-Admin-Token，匿名访问返回 403；定时任务在 Asia/Shanghai 收盘后运行，失败自动重试。</p>
      </div>
    </StateBlock>
  </MainLayout>
</template>
