<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { api, errorMessage } from '../api/client'
import QuoteRow from '../components/QuoteRow.vue'

const loading = ref(true)
const err = ref('')
const status = ref<any>({})
const indices = ref<any[]>([])
const breadth = ref<any>({})
const uni = ref<any[]>([])
const quoteMap = ref<Record<string, any>>({})
const rankKind = ref('gainers')
const sectorKind = ref('industry')
const ranks = ref<any[]>([])
const sectors = ref<any[]>([])
const rankNote = ref('')
const searchText = ref('')
const searchResults = ref<any[]>([])
const sortKey = ref('pct_change')
const sortAsc = ref(false)
const showAll = ref(false)

async function load() {
  loading.value = true; err.value = ''
  const jobs: [string, Promise<any>][] = [
    ['status', api.marketStatus()], ['indices', api.indices()],
    ['breadth', api.breadth()], ['universe', api.universe()],
  ]
  const settled = await Promise.allSettled(jobs.map(([, p]) => p))
  settled.forEach((s, i) => { if (s.status === 'fulfilled') {
    const k = jobs[i][0]
    if (k === 'status') status.value = s.value
    if (k === 'indices') indices.value = s.value.data || []
    if (k === 'breadth') breadth.value = s.value
    if (k === 'universe') uni.value = s.value.data || []
  } })
  if (settled[1].status === 'rejected') err.value = errorMessage(settled[1].reason)
  await Promise.all([loadQuotes(), loadRanks(), loadSectors()])
  loading.value = false
}
async function loadQuotes() {
  try {
    const codes = uni.value.map(u => u.code)
    const d = await api.quotes(codes)
    const m: Record<string, any> = {}
    ;(d.data || []).forEach((q: any) => { m[q.code] = q })
    quoteMap.value = m
  } catch (e) { err.value = errorMessage(e) }
}
async function loadRanks() {
  try {
    const d = await api.rankings(rankKind.value, 8)
    ranks.value = d.data || []; rankNote.value = d.note || ''
  } catch (e) { ranks.value = []; rankNote.value = errorMessage(e) }
}
async function loadSectors() {
  try { const d = await api.sectors(sectorKind.value, 8); sectors.value = d.data || [] }
  catch { sectors.value = [] }
}
watch(rankKind, loadRanks)
watch(sectorKind, loadSectors)
watch(searchText, async (v) => {
  if (!v.trim()) { searchResults.value = []; return }
  try { searchResults.value = (await api.search(v.trim())).slice(0, 8) }
  catch { searchResults.value = [] }
})

const list = computed(() => {
  const arr = uni.value.map(u => ({ ...u, ...(quoteMap.value[u.code] || {}) }))
  arr.sort((a, b) => {
    const x = Number(a[sortKey.value] ?? 0), y = Number(b[sortKey.value] ?? 0)
    return sortAsc.value ? x - y : y - x
  })
  return showAll.value ? arr : arr.slice(0, 12)
})
function sort(k: string) {
  if (sortKey.value === k) sortAsc.value = !sortAsc.value
  else { sortKey.value = k; sortAsc.value = false }
}
const statusText = computed(() => {
  const d = status.value?.date || ''
  return status.value?.is_trading ? '交易中' : '闭市'
})
function fmtDate(s: string) { return s && s.length === 8 ? `${s.slice(0,4)}-${s.slice(4,6)}-${s.slice(6)}` : (s || '--') }
function yi(v: number) { return v >= 1e8 ? (v / 1e8).toFixed(2) + '亿' : (v / 1e4).toFixed(2) + '万' }
onMounted(load)
</script>

<template>
  <div class="page">
    <!-- 搜索 -->
    <div class="search-box">
      <div class="field">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#98a1ae" stroke-width="2">
          <circle cx="11" cy="11" r="7" /><path d="M20 20l-4-4" /></svg>
        <input v-model="searchText" placeholder="输入股票代码 / 名称搜索" aria-label="股票搜索" />
        <button v-if="searchText" class="btn" @click="searchText = ''">清除</button>
      </div>
    </div>
    <div v-if="searchResults.length" class="search-results">
      <QuoteRow v-for="(r, i) in searchResults" :key="r.code" :q="r" :suffix="r.is_index ? '指数' : ''" />
    </div>

    <!-- 交易状态 -->
    <div class="status-line">
      <span class="dot" :class="{ open: status.is_trading }"></span>
      <span><b>{{ statusText }}</b> · {{ fmtDate(status.date) }}</span>
      <span style="flex:1"></span>
      <span>交易时段 09:30-11:30 / 13:00-15:00</span>
    </div>

    <!-- 四大指数 -->
    <div class="index-strip">
      <div v-for="q in indices" :key="q.code" class="index-cell" @click="$router.push('/stock/' + q.code)">
        <div class="nm">{{ q.name }}</div>
        <div class="px num" :class="q.pct_change > 0 ? 'up' : q.pct_change < 0 ? 'down' : 'flat'">{{ Number(q.price||0).toFixed(2) }}</div>
        <div class="ch num" :class="q.pct_change > 0 ? 'up' : q.pct_change < 0 ? 'down' : 'flat'">
          {{ q.change > 0 ? '+' : '' }}{{ Number(q.change||0).toFixed(2) }}　{{ q.pct_change > 0 ? '+' : '' }}{{ Number(q.pct_change||0).toFixed(2) }}%
        </div>
      </div>
      <div v-if="loading && !indices.length" class="loading" style="grid-column:1/-1">正在加载指数行情…</div>
    </div>
    <div v-if="err" class="err">{{ err }}</div>

    <div class="gap"></div>
    <!-- 市场涨跌家数 -->
    <div class="sec-head"><i class="bar"></i><h3>市场涨跌家数</h3><span class="spacer"></span>
      <span class="more">{{ breadth.updated_at ? '已更新' : '' }}</span></div>
    <div class="breadth">
      <span class="lbl up">上涨 <b class="num">{{ breadth.advancers ?? '--' }}</b></span>
      <div class="bar">
        <i class="u" :style="{ width: ((breadth.advancers||0)/Math.max(1,(breadth.advancers||0)+(breadth.decliners||0)+(breadth.unchanged||0))*100)+'%' }"></i>
        <i class="f" :style="{ width: ((breadth.unchanged||0)/Math.max(1,(breadth.advancers||0)+(breadth.decliners||0)+(breadth.unchanged||0))*100)+'%' }"></i>
        <i class="d" :style="{ width: ((breadth.decliners||0)/Math.max(1,(breadth.advancers||0)+(breadth.decliners||0)+(breadth.unchanged||0))*100)+'%' }"></i>
      </div>
      <span class="lbl down">下跌 <b class="num">{{ breadth.decliners ?? '--' }}</b></span>
    </div>
    <div class="tip">{{ breadth.scope || '统计口径加载中' }}</div>

    <!-- 排行榜 -->
    <div class="sec-head"><i class="bar"></i><h3>行情排行</h3></div>
    <div class="seg">
      <button :class="{ on: rankKind === 'gainers' }" @click="rankKind = 'gainers'">涨幅排行</button>
      <button :class="{ on: rankKind === 'losers' }" @click="rankKind = 'losers'">跌幅排行</button>
      <button :class="{ on: rankKind === 'amount' }" @click="rankKind = 'amount'">成交额排行</button>
    </div>
    <div class="thead"><span class="grow">名称 / 代码</span><span class="s">最新价</span><span class="s pct">涨跌幅</span></div>
    <template v-if="ranks.length">
      <QuoteRow v-for="(r, i) in ranks" :key="r.code + rankKind" :q="r" :rank="i + 1"
                :suffix="rankKind === 'amount' ? r.amount_text : ''" />
    </template>
    <div v-else class="empty">榜单数据暂不可用</div>
    <div class="tip">{{ rankNote }}</div>

    <div class="gap"></div>
    <!-- 板块 -->
    <div class="sec-head"><i class="bar"></i><h3>板块行情</h3></div>
    <div class="seg">
      <button :class="{ on: sectorKind === 'industry' }" @click="sectorKind = 'industry'">行业板块</button>
      <button :class="{ on: sectorKind === 'concept' }" @click="sectorKind = 'concept'">概念板块</button>
    </div>
    <div class="sector-grid">
      <div v-for="s in sectors" :key="s.name" class="cell">
        <div class="n">{{ s.name }}</div>
        <div class="v num" :class="s.pct_change > 0 ? 'up' : s.pct_change < 0 ? 'down' : 'flat'">
          {{ s.pct_change > 0 ? '+' : '' }}{{ Number(s.pct_change||0).toFixed(2) }}%
        </div>
        <div class="l">{{ s.leader ? '领涨 ' + s.leader : (s.net_inflow != null ? '净流入 ' + Number(s.net_inflow).toFixed(2) + '亿' : '') }}</div>
      </div>
    </div>
    <div v-if="!sectors.length" class="empty">板块数据暂不可用</div>

    <div class="gap"></div>
    <!-- 股票行情列表 -->
    <div class="sec-head"><i class="bar"></i><h3>沪深行情</h3><span class="spacer"></span>
      <span class="more">共 {{ uni.length }} 只标的</span></div>
    <div class="thead">
      <span class="grow">名称 / 代码</span>
      <span class="s sortable" :class="{ on: sortKey === 'price' }" @click="sort('price')">最新价{{ sortKey==='price' ? (sortAsc?'↑':'↓') : '' }}</span>
      <span class="s pct sortable" :class="{ on: sortKey === 'pct_change' }" @click="sort('pct_change')">涨跌幅{{ sortKey==='pct_change' ? (sortAsc?'↑':'↓') : '' }}</span>
    </div>
    <QuoteRow v-for="q in list" :key="q.code" :q="q" :suffix="q.industry" />
    <button class="btn-primary" style="margin:0;border-radius:0;height:38px" @click="showAll = !showAll">
      {{ showAll ? '收起列表' : '展开全部 ' + uni.length + ' 只' }}
    </button>
    <div class="tip">行情来源：同花顺公开行情接口 / 腾讯财经公开报价；报价为交易所快照，非逐笔推送。</div>
  </div>
</template>
