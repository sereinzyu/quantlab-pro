<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api, errorMessage } from '../api/client'
import MarketChart from '../components/MarketChart.vue'
import { isWatched, toggleWatch } from '../utils/watchlist'

const route = useRoute(), router = useRouter()
const code = computed(() => String(route.params.code || '600519'))
const detail = ref<any>({})
const minute = ref<any>({})
const fiveDay = ref<any>({})
const kline = ref<any>({})
const loading = ref(true)
const err = ref('')
const period = ref('minute')     // minute | fiveday | day | week | month
const indicator = ref('MACD')
const showMA = ref(true)
const watched = ref(false)
const expanded = ref(false)

const periods = [
  { k: 'minute', t: '分时' }, { k: 'fiveday', t: '五日' }, { k: 'day', t: '日K' },
  { k: 'week', t: '周K' }, { k: 'month', t: '月K' },
]
const isKline = computed(() => ['day', 'week', 'month'].includes(period.value))
const pct = computed(() => Number(detail.value?.pct_change ?? 0))
const cls = computed(() => pct.value > 0 ? 'up' : pct.value < 0 ? 'down' : 'flat')

async function loadAll() {
  loading.value = true; err.value = ''
  const [d, m, f, k] = await Promise.allSettled([
    api.detail(code.value), api.minute(code.value), api.fiveDay(code.value), api.kline(code.value, 'day', 160),
  ])
  if (d.status === 'fulfilled') detail.value = d.value; else err.value = errorMessage(d.reason)
  if (m.status === 'fulfilled') minute.value = m.value
  if (f.status === 'fulfilled') fiveDay.value = f.value
  if (k.status === 'fulfilled') kline.value = k.value
  watched.value = isWatched(code.value)
  loading.value = false
}
async function loadKline() {
  if (!isKline.value) return
  try { kline.value = await api.kline(code.value, period.value, 160) } catch (e) { err.value = errorMessage(e) }
}
watch(period, loadKline)
watch(code, loadAll)
onMounted(loadAll)

function doWatch() { watched.value = toggleWatch(code.value) }
function fmt(v: any, d = 2) { const n = Number(v); return Number.isFinite(n) ? n.toFixed(d) : '--' }
function yi(v: any) {
  const n = Number(v); if (!Number.isFinite(n)) return '--'
  return n >= 1e8 ? (n / 1e8).toFixed(2) + '亿' : (n / 1e4).toFixed(2) + '万'
}
function wanShou(v: any) { const n = Number(v); return Number.isFinite(n) ? (n / 1e4).toFixed(2) + '万手' : '--' }
const kv = computed(() => [
  ['今开', fmt(detail.value?.open), cls.value], ['昨收', fmt(detail.value?.prev_close), ''],
  ['最高', fmt(detail.value?.high), 'up'], ['最低', fmt(detail.value?.low), 'down'],
  ['成交量', wanShou(detail.value?.volume), ''], ['成交额', yi(detail.value?.amount), ''],
  ['换手率', fmt(detail.value?.turnover_rate) + '%', ''], ['振幅', fmt(detail.value?.amplitude) + '%', ''],
  ['市盈率', fmt(detail.value?.pe_ratio), ''], ['市净率', fmt(detail.value?.pb_ratio), ''],
  ['总市值', fmt(detail.value?.total_market_cap, 0) + '亿', ''], ['量比', fmt(detail.value?.volume_ratio), ''],
  ['涨停', fmt(detail.value?.limit_up), 'up'], ['跌停', fmt(detail.value?.limit_down), 'down'],
  ['均价', fmt(detail.value?.avg_price), ''], ['状态', detail.value?.status || '--', ''],
])
</script>

<template>
  <div class="page no-tab">
    <div class="nav-back">
      <button class="back" @click="router.back()" aria-label="返回">‹</button>
      <span class="t">个股行情</span>
      <button class="r" @click="doWatch">{{ watched ? '✓ 已自选' : '+ 加自选' }}</button>
    </div>

    <div v-if="loading" class="loading">正在加载 {{ code }} 行情…</div>
    <template v-else>
      <div class="detail-head">
        <div class="title"><b>{{ detail.name || code }}</b><span class="num">{{ detail.code || code }}</span>
          <span class="badge">{{ detail.status || '行情快照' }}</span></div>
        <div class="quote">
          <span class="big num" :class="cls">{{ fmt(detail.price) }}</span>
          <span class="chg num" :class="cls">{{ detail.change > 0 ? '+' : '' }}{{ fmt(detail.change) }}</span>
          <span class="chg num" :class="cls">{{ pct > 0 ? '+' : '' }}{{ fmt(pct) }}%</span>
          <span class="status">{{ detail.update_time || '' }}</span>
        </div>
      </div>
      <div class="kv-grid">
        <div v-for="(item, i) in kv" :key="i" class="kv">
          <span>{{ item[0] }}</span><b class="num" :class="item[2]">{{ item[1] }}</b>
        </div>
      </div>

      <!-- 周期切换 -->
      <div class="seg">
        <button v-for="p in periods" :key="p.k" :class="{ on: period === p.k }" @click="period = p.k">{{ p.t }}</button>
      </div>

      <!-- 图表 -->
      <div class="chart-wrap">
        <MarketChart v-if="period === 'minute'" kind="minute" :points="minute.data || []"
                     :prev-close="minute.prev_close || detail.prev_close" :height="230" />
        <MarketChart v-else-if="period === 'fiveday'" kind="fiveday" :rows="fiveDay.data || []"
                     :prev-close="detail.prev_close" :height="230" />
        <MarketChart v-else kind="kline" :rows="kline.data || []" :period="period"
                     :indicator="indicator" :ma="showMA" :height="300" />
      </div>

      <div v-if="period === 'minute'" class="chart-legend">
        <span class="up">— 价格</span><span style="color:#e8a13a">— 均价</span>
        <span class="muted">分时 {{ minute.count || 0 }} 点 · {{ minute.date || '' }}</span>
      </div>
      <div v-else-if="period === 'fiveday'" class="chart-note">
        近 5 交易日收盘走势（{{ fiveDay.count || 0 }} 根真实日K）；{{ fiveDay.note || '' }}
      </div>
      <div v-else class="chart-legend">
        <span v-for="(c, n) in { MA5:'#e8a13a', MA10:'#2b6cd4', MA20:'#9b59d0', MA60:'#12a5a5' }" :key="n"
              :style="{ color: c }">— {{ n }}</span>
        <button class="btn-line" style="height:22px;padding:0 8px;font-size:10px"
                :class="{ on: showMA }" @click="showMA = !showMA">均线 {{ showMA ? '开' : '关' }}</button>
      </div>

      <!-- 技术指标切换 -->
      <div v-if="isKline" class="indicator-pane">
        <div class="seg">
          <button v-for="it in ['MACD','KDJ','RSI']" :key="it" :class="{ on: indicator === it }"
                  @click="indicator = it">{{ it }}</button>
          <button :class="{ on: indicator === 'VOL' }" @click="indicator = 'VOL'">成交量</button>
        </div>
        <div class="chart-note">
          副图指标：{{ indicator === 'VOL' ? '成交量（主图下方第一副图常驻展示）' : indicator }}
          · K线 {{ kline.count || 0 }} 根 · 来源 {{ kline.source || '同花顺公开行情接口' }}
          · 支持触屏长按查看每日开高低收与成交量
        </div>
      </div>

      <div class="gap"></div>
      <!-- 明细（可展开） -->
      <div class="sec-head"><i class="bar"></i><h3>行情明细</h3><span class="spacer"></span>
        <span class="more">{{ detail.source || '' }}</span></div>
      <div class="detail-row expandable" @click="expanded = !expanded">
        <div class="l"><b>盘口与指标口径</b><span>{{ expanded ? '收起 ∧' : '展开 ∨' }}</span></div>
      </div>
      <div v-if="expanded" class="expand-body">
        <div class="l"><span>涨跌额 / 涨跌幅</span><b class="num" :class="cls">{{ fmt(detail.change) }} / {{ fmt(pct) }}%</b></div>
        <div class="l"><span>涨停 / 跌停</span><b class="num">{{ fmt(detail.limit_up) }} / {{ fmt(detail.limit_down) }}</b></div>
        <div class="l"><span>流通市值 / 总市值</span><b class="num">{{ fmt(detail.total_market_cap, 0) }} 亿</b></div>
        <div class="l"><span>均价 / 量比</span><b class="num">{{ fmt(detail.avg_price) }} / {{ fmt(detail.volume_ratio) }}</b></div>
        <div class="l"><span>数据类型</span><b>{{ detail.data_type || 'real_market_quotes' }}</b></div>
        <div class="l"><span>更新时间</span><b>{{ detail.update_time || detail.updated_at || '--' }}</b></div>
      </div>

      <div class="form">
        <button class="btn-primary" @click="router.push('/research')">前往量化研究 · 回测该标的</button>
      </div>
      <div v-if="err" class="err">{{ err }}</div>
      <div class="tip">行情来源：{{ detail.source || '同花顺公开行情接口 + 腾讯财经公开报价' }}；行情为交易所快照，以交易所最终数据为准。</div>
    </template>
  </div>
</template>
