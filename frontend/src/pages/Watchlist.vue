<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { api, errorMessage } from '../api/client'
import QuoteRow from '../components/QuoteRow.vue'
import { getWatchlist, toggleWatch } from '../utils/watchlist'

const codes = ref<string[]>([])
const quotes = ref<Record<string, any>>({})
const err = ref('')
const edit = ref(false)
const sortKey = ref('pct_change')
const sortAsc = ref(false)
const indices = ref<any[]>([])

async function load() {
  codes.value = getWatchlist()
  err.value = ''
  const [q, i] = await Promise.allSettled([api.quotes(codes.value), api.indices()])
  if (q.status === 'fulfilled') {
    const m: Record<string, any> = {}
    ;(q.value.data || []).forEach((x: any) => { m[x.code] = x })
    quotes.value = m
  } else err.value = errorMessage(q.reason)
  if (i.status === 'fulfilled') indices.value = i.value.data || []
}
function remove(c: string) { toggleWatch(c); load() }
function sort(k: string) {
  if (sortKey.value === k) sortAsc.value = !sortAsc.value
  else { sortKey.value = k; sortAsc.value = false }
}
const list = computed(() => {
  const arr = codes.value.map(c => ({ code: c, ...(quotes.value[c] || {}) }))
  arr.sort((a, b) => {
    const x = Number(a[sortKey.value] ?? 0), y = Number(b[sortKey.value] ?? 0)
    return sortAsc.value ? x - y : y - x
  })
  return arr
})
const adv = computed(() => list.value.filter(q => (q.pct_change || 0) > 0).length)
const dec = computed(() => list.value.filter(q => (q.pct_change || 0) < 0).length)
onMounted(load)
</script>

<template>
  <div class="page">
    <div class="status-line">
      <span class="dot open"></span><span>我的自选 <b class="num">{{ codes.length }}</b> 只</span>
      <span style="flex:1"></span>
      <span class="up">涨 {{ adv }}</span><span class="down">跌 {{ dec }}</span>
      <button class="btn-line" style="height:24px;padding:0 8px;font-size:11px" @click="edit = !edit">{{ edit ? '完成' : '编辑' }}</button>
    </div>

    <div class="index-strip">
      <div v-for="q in indices" :key="q.code" class="index-cell">
        <div class="nm">{{ q.name }}</div>
        <div class="px num" :class="q.pct_change > 0 ? 'up' : q.pct_change < 0 ? 'down' : 'flat'">{{ Number(q.price||0).toFixed(2) }}</div>
        <div class="ch num" :class="q.pct_change > 0 ? 'up' : q.pct_change < 0 ? 'down' : 'flat'">
          {{ q.pct_change > 0 ? '+' : '' }}{{ Number(q.pct_change||0).toFixed(2) }}%
        </div>
      </div>
    </div>

    <div class="gap"></div>
    <div class="sec-head"><i class="bar"></i><h3>自选行情</h3><span class="spacer"></span>
      <span class="more">{{ edit ? '点击右侧删除' : '点击进入个股详情' }}</span></div>
    <div class="thead">
      <span class="grow">名称 / 代码</span>
      <span class="s sortable" :class="{ on: sortKey === 'price' }" @click="sort('price')">最新价{{ sortKey==='price' ? (sortAsc?'↑':'↓') : '' }}</span>
      <span class="s pct sortable" :class="{ on: sortKey === 'pct_change' }" @click="sort('pct_change')">涨跌幅{{ sortKey==='pct_change' ? (sortAsc?'↑':'↓') : '' }}</span>
    </div>
    <template v-if="list.length">
      <div v-for="q in list" :key="q.code" class="row">
        <div class="grow col" @click="$router.push('/stock/' + q.code)">
          <div class="name">{{ q.name || q.code }}</div><div class="code num">{{ q.code }}</div>
        </div>
        <div class="px-cell num" :class="q.pct_change > 0 ? 'up' : q.pct_change < 0 ? 'down' : 'flat'">
          {{ Number(q.price || 0).toFixed(2) }}</div>
        <div class="pct-cell num" :class="q.pct_change > 0 ? 'u' : q.pct_change < 0 ? 'd' : 'f'"
             @click="$router.push('/stock/' + q.code)">
          {{ (q.pct_change || 0) > 0 ? '+' : '' }}{{ Number(q.pct_change||0).toFixed(2) }}%</div>
        <button v-if="edit" class="btn-line" style="height:26px;padding:0 8px;margin-left:8px;font-size:11px;color:var(--up)"
                @click="remove(q.code)">删除</button>
      </div>
    </template>
    <div v-else class="empty">暂无自选股，去「行情」页搜索并添加</div>
    <div v-if="err" class="err">{{ err }}</div>
    <div class="form"><button class="btn-primary" @click="$router.push('/quotes')">去行情页添加自选</button></div>
    <div class="tip">自选股保存在当前浏览器本地；报价来源同花顺公开行情接口 / 腾讯财经公开报价。</div>
  </div>
</template>
