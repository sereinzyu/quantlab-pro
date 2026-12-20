<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { api, errorMessage } from '../api/client'
import QuoteRow from '../components/QuoteRow.vue'

const breadth = ref<any>({})
const sentiment = ref<any>({})
const sectors = ref<any[]>([])
const sectorKind = ref('industry')
const ranks = ref<any[]>([])
const rankKind = ref('gainers')
const dataStatus = ref<any>({})
const manifest = ref<any>({})
const indicatorList = ref<string[]>([])
const open = ref<Record<string, boolean>>({})
const err = ref('')

async function load() {
  err.value = ''
  const keys = ['breadth', 'sentiment', 'sectors', 'ranks', 'dataStatus', 'manifest', 'indicatorList']
  const jobs = [api.breadth(), api.sentiment(), api.sectors('industry', 10), api.rankings('gainers', 6),
                api.dataStatus(), api.manifest(), api.indicatorList()]
  const res = await Promise.allSettled(jobs)
  res.forEach((r, i) => { if (r.status === 'fulfilled') {
    const k = keys[i]
    if (k === 'breadth') breadth.value = r.value
    if (k === 'sentiment') sentiment.value = r.value
    if (k === 'sectors') sectors.value = r.value.data || []
    if (k === 'ranks') ranks.value = r.value.data || []
    if (k === 'dataStatus') dataStatus.value = r.value
    if (k === 'manifest') manifest.value = r.value
    if (k === 'indicatorList') indicatorList.value = r.value.indicators || []
  } })
  const failed = res.filter(r => r.status === 'rejected')
  if (failed.length) err.value = errorMessage(failed[0].reason)
}
async function switchSector(k: string) {
  sectorKind.value = k
  try { sectors.value = (await api.sectors(k, 10)).data || [] } catch { sectors.value = [] }
}
async function switchRank(k: string) {
  rankKind.value = k
  try { ranks.value = (await api.rankings(k, 6)).data || [] } catch { ranks.value = [] }
}
function toggle(k: string) { open.value[k] = !open.value[k] }
onMounted(load)
</script>

<template>
  <div class="page">
    <div class="sec-head"><i class="bar"></i><h3>市场涨跌家数</h3><span class="spacer"></span>
      <span class="more">{{ breadth.scope || '' }}</span></div>
    <div class="breadth">
      <span class="lbl up">上涨 <b class="num">{{ breadth.advancers ?? '--' }}</b></span>
      <div class="bar">
        <i class="u" :style="{ width: ((breadth.advancers||0)/Math.max(1,(breadth.advancers||0)+(breadth.decliners||0)+(breadth.unchanged||0))*100)+'%' }"></i>
        <i class="f" :style="{ width: ((breadth.unchanged||0)/Math.max(1,(breadth.advancers||0)+(breadth.decliners||0)+(breadth.unchanged||0))*100)+'%' }"></i>
        <i class="d" :style="{ width: ((breadth.decliners||0)/Math.max(1,(breadth.advancers||0)+(breadth.decliners||0)+(breadth.unchanged||0))*100)+'%' }"></i>
      </div>
      <span class="lbl down">下跌 <b class="num">{{ breadth.decliners ?? '--' }}</b></span>
    </div>

    <!-- 市场情绪 -->
    <div class="sec-head"><i class="bar"></i><h3>市场情绪</h3><span class="spacer"></span>
      <span class="more">{{ sentiment.source || '' }}</span></div>
    <div class="metric-grid">
      <div class="m"><div class="k">样本数</div><div class="v num">{{ sentiment.sample_size ?? '--' }}</div></div>
      <div class="m"><div class="k">上涨占比</div><div class="v num up">{{ sentiment.up_ratio != null ? Number(sentiment.up_ratio).toFixed(1) + '%' : '--' }}</div></div>
      <div class="m"><div class="k">平均涨跌幅</div><div class="v num" :class="(sentiment.avg_change||0)>0?'up':'down'">{{ sentiment.avg_change != null ? Number(sentiment.avg_change).toFixed(2)+'%' : '--' }}</div></div>
    </div>
    <div class="detail-row expandable" @click="toggle('sentiment')">
      <div class="l"><b>情绪指标口径与明细</b><span>{{ open.sentiment ? '收起 ∧' : '展开 ∨' }}</span></div>
    </div>
    <div v-if="open.sentiment" class="expand-body">
      <div v-for="(v, k) in (sentiment.metrics || {})" :key="k" class="l"><span>{{ k }}</span><b class="num">{{ v }}</b></div>
      <div class="l"><span>统计范围</span><b>{{ sentiment.stat_scope || sentiment.note || '--' }}</b></div>
      <div class="l"><span>数据状态</span><b>{{ sentiment.status || '--' }}</b></div>
      <div class="l"><span>更新时间</span><b>{{ sentiment.updated_at || '--' }}</b></div>
    </div>

    <div class="gap"></div>
    <!-- 板块 -->
    <div class="sec-head"><i class="bar"></i><h3>板块排行</h3></div>
    <div class="seg">
      <button :class="{ on: sectorKind === 'industry' }" @click="switchSector('industry')">行业板块</button>
      <button :class="{ on: sectorKind === 'concept' }" @click="switchSector('concept')">概念板块</button>
    </div>
    <div v-for="(s, i) in sectors" :key="s.name" class="detail-row">
      <div class="l"><b>{{ i + 1 }}. {{ s.name }}</b>
        <b class="num" :class="s.pct_change > 0 ? 'up' : s.pct_change < 0 ? 'down' : 'flat'">
          {{ s.pct_change > 0 ? '+' : '' }}{{ Number(s.pct_change||0).toFixed(2) }}%</b></div>
      <div class="l"><span>{{ s.leader ? '领涨 ' + s.leader : '' }}</span>
        <span>涨 {{ s.advancers || '--' }} / 跌 {{ s.decliners || '--' }}</span></div>
    </div>
    <div v-if="!sectors.length" class="empty">板块数据暂不可用</div>

    <div class="gap"></div>
    <!-- 排行榜 -->
    <div class="sec-head"><i class="bar"></i><h3>个股排行</h3></div>
    <div class="seg">
      <button :class="{ on: rankKind === 'gainers' }" @click="switchRank('gainers')">涨幅</button>
      <button :class="{ on: rankKind === 'losers' }" @click="switchRank('losers')">跌幅</button>
      <button :class="{ on: rankKind === 'amount' }" @click="switchRank('amount')">成交额</button>
    </div>
    <QuoteRow v-for="(r, i) in ranks" :key="r.code + rankKind" :q="r" :rank="i + 1"
              :suffix="rankKind === 'amount' ? r.amount_text : ''" />

    <div class="gap"></div>
    <!-- 数据中心（原复杂表格改为可展开列表） -->
    <div class="sec-head"><i class="bar"></i><h3>数据中心</h3></div>
    <div class="detail-row expandable" @click="toggle('data')">
      <div class="l"><b>数据源状态与覆盖</b><span>{{ open.data ? '收起 ∧' : '展开 ∨' }}</span></div>
    </div>
    <div v-if="open.data" class="expand-body">
      <div class="l"><span>数据源</span><b>{{ dataStatus.provider?.source || manifest.active_manifest?.source || '--' }}</b></div>
      <div class="l"><span>数据类型</span><b>{{ dataStatus.provider?.data_type || '--' }}</b></div>
      <div class="l"><span>日K覆盖</span><b class="num">{{ dataStatus.coverage?.bars ?? '--' }} 根</b></div>
      <div class="l"><span>标的数</span><b class="num">{{ dataStatus.coverage?.symbols ?? '--' }}</b></div>
      <div class="l"><span>质量问题</span><b class="num">{{ dataStatus.quality_issues ?? '--' }}</b></div>
      <div class="l"><span>最近同步</span><b>{{ dataStatus.last_sync_at || '--' }}</b></div>
      <div v-for="(s, i) in (dataStatus.recent_syncs || []).slice(0, 5)" :key="i" class="l">
        <span>{{ s.task }}</span><b>{{ s.status }} · {{ s.rows ?? 0 }} 行</b></div>
    </div>
    <div class="detail-row expandable" @click="toggle('manifest')">
      <div class="l"><b>数据清单与授权</b><span>{{ open.manifest ? '收起 ∧' : '展开 ∨' }}</span></div>
    </div>
    <div v-if="open.manifest" class="expand-body">
      <div class="l"><span>当前数据源</span><b>{{ manifest.active_provider || '--' }}</b></div>
      <div class="l"><span>来源</span><b>{{ manifest.active_manifest?.source || '--' }}</b></div>
      <div class="l"><span>时间范围</span><b>{{ manifest.active_manifest?.date_range?.start || '--' }} ~ {{ manifest.active_manifest?.date_range?.end || '--' }}</b></div>
      <div class="l"><span>授权说明</span><b>{{ manifest.active_manifest?.license_note || '--' }}</b></div>
      <div class="l"><span>公网展示</span><b>{{ manifest.active_manifest?.public_display_allowed ? '允许' : '不允许' }}</b></div>
    </div>
    <div class="detail-row expandable" @click="toggle('ind')">
      <div class="l"><b>技术指标清单（{{ indicatorList.length }}）</b><span>{{ open.ind ? '收起 ∧' : '展开 ∨' }}</span></div>
    </div>
    <div v-if="open.ind" class="expand-body">
      <div v-for="n in indicatorList" :key="n" class="l"><span>{{ n }}</span><b>已支持</b></div>
    </div>
    <div v-if="err" class="err">{{ err }}</div>
    <div class="tip">所有统计均标注计算口径；数据来自同花顺公开行情接口与腾讯财经公开报价。</div>
  </div>
</template>
