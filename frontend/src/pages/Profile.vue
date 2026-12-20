<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { api } from '../api/client'
import { getWatchlist } from '../utils/watchlist'

const info = ref<any>({})
const manifest = ref<any>({})
const status = ref<any>({})
const providers = ref<any[]>([])
const watchCount = ref(0)
const open = ref<Record<string, boolean>>({})
function toggle(k: string) { open.value[k] = !open.value[k] }
onMounted(async () => {
  watchCount.value = getWatchlist().length
  const [i, m, s, p] = await Promise.allSettled([api.systemInfo(), api.manifest(), api.dataStatus(), api.providers()])
  if (i.status === 'fulfilled') info.value = i.value
  if (m.status === 'fulfilled') manifest.value = m.value
  if (s.status === 'fulfilled') status.value = s.value
  if (p.status === 'fulfilled') providers.value = p.value.providers || []
})
</script>

<template>
  <div class="page">
    <div class="profile-head">
      <div class="logo">Q</div>
      <div><div class="n">QuantLab Pro</div><div class="d">A 股行情 · 量化研究终端</div></div>
    </div>
    <div class="metric-grid">
      <div class="m"><div class="k">自选股</div><div class="v num">{{ watchCount }}</div></div>
      <div class="m"><div class="k">研究标的</div><div class="v num">{{ manifest.active_manifest?.universe_size || '--' }}</div></div>
      <div class="m"><div class="k">日K覆盖</div><div class="v num">{{ status.coverage?.bars || '--' }}</div></div>
    </div>

    <div class="gap"></div>
    <div class="sec-head"><i class="bar"></i><h3>快捷入口</h3></div>
    <div class="detail-row expandable" @click="$router.push('/watchlist')"><div class="l"><b>我的自选</b><span>›</span></div></div>
    <div class="detail-row expandable" @click="$router.push('/research')"><div class="l"><b>量化研究 / 策略回测</b><span>›</span></div></div>
    <div class="detail-row expandable" @click="$router.push('/market')"><div class="l"><b>市场统计 / 数据中心</b><span>›</span></div></div>
    <div class="detail-row expandable" @click="$router.push('/stock/600519')"><div class="l"><b>个股行情示例</b><span>›</span></div></div>

    <div class="gap"></div>
    <div class="sec-head"><i class="bar"></i><h3>数据与系统</h3></div>
    <div class="info-line"><span>当前数据源</span><b>{{ manifest.active_provider || '--' }}</b></div>
    <div class="info-line"><span>数据来源</span><b>{{ manifest.active_manifest?.source || '同花顺公开行情接口 / 腾讯财经公开报价' }}</b></div>
    <div class="info-line"><span>数据类型</span><b>{{ manifest.active_manifest?.data_type || 'real_market_quotes' }}</b></div>
    <div class="info-line"><span>时间范围</span><b>{{ manifest.active_manifest?.date_range?.start || '1990-12-19' }} 起</b></div>
    <div class="info-line"><span>服务版本</span><b>{{ info.version || '--' }}</b></div>
    <div class="info-line"><span>运行环境</span><b>{{ info.env || '--' }} · {{ info.timezone || 'Asia/Shanghai' }}</b></div>
    <div class="info-line"><span>定时同步</span><b>{{ info.sync_enabled ? '已启用' : '未启用' }}</b></div>

    <div class="detail-row expandable" @click="toggle('lic')">
      <div class="l"><b>数据来源与使用说明</b><span>{{ open.lic ? '收起 ∧' : '展开 ∨' }}</span></div>
    </div>
    <div v-if="open.lic" class="expand-body">
      <div class="l"><span>实时报价</span><b>腾讯财经公开报价接口</b></div>
      <div class="l"><span>日K / 周K / 月K</span><b>同花顺公开行情接口</b></div>
      <div class="l"><span>分时 / 个股详情</span><b>同花顺公开行情接口</b></div>
      <div class="l"><span>排行榜 / 板块</span><b>同花顺公开行情榜单</b></div>
      <div class="l"><span>授权说明</span><b style="max-width:72%;text-align:right">{{ manifest.active_manifest?.license_note || '' }}</b></div>
      <div class="l"><span>公网展示</span><b>{{ manifest.active_manifest?.public_display_allowed ? '允许' : '不允许' }}</b></div>
    </div>
    <div class="detail-row expandable" @click="toggle('prov')">
      <div class="l"><b>可插拔数据源（{{ providers.length }}）</b><span>{{ open.prov ? '收起 ∧' : '展开 ∨' }}</span></div>
    </div>
    <div v-if="open.prov" class="expand-body">
      <div v-for="p in providers" :key="p.name" class="l"><span>{{ p.name }}{{ p.active ? ' · 当前' : '' }}</span>
        <b>{{ p.role }} · {{ p.available_in_public_deploy ? '可公开展示' : '仅本地' }}</b></div>
    </div>
    <div class="tip">
      行情为交易所公开快照，以交易所最终数据为准；回测与统计结果仅用于研究，不构成投资建议。
    </div>
    <div class="tip">
      接口文档：<a href="/docs" target="_blank" style="color:var(--blue)">/docs</a> ·
      源码仓库：<a href="https://github.com/sereinzyu/quantlab-pro" target="_blank" style="color:var(--blue)">GitHub</a>
    </div>
  </div>
</template>
