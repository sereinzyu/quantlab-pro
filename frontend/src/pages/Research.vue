<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { api, errorMessage } from '../api/client'
import MarketChart from '../components/MarketChart.vue'

const tab = ref('backtest')
const loading = ref(false)
const err = ref('')
const result = ref<any>(null)
const runs = ref<any[]>([])
const perf = ref<any>(null)
const sens = ref<any>(null)
const selectedRun = ref('')
const indData = ref<any>(null)
const openTrades = ref(false)
const openRun = ref<Record<string, boolean>>({})
const openInd = ref(false)

const form = ref({
  code: '600519', strategy: 'ma_cross', start: '2024-01-01', end: '2026-12-20',
  fast: 5, slow: 20, initial_capital: 1000000,
  fee_rate: 0.0003, tax_rate: 0.001, slippage: 0.001,
})
const indForm = ref({ code: '600519', name: 'MACD', period: 14 })

const strategies = [
  { k: 'ma_cross', t: '双均线' }, { k: 'rsi', t: 'RSI 反转' }, { k: 'boll', t: '布林带' },
]
const indNames = ['MA', 'EMA', 'MACD', 'RSI', 'BOLL', 'KDJ', 'ATR', 'ADX', 'OBV', 'CDLDOJI']
const metricLabels: Record<string, string> = {
  total_return: '总收益', annual_return: '年化收益', max_drawdown: '最大回撤',
  sharpe: '夏普比率', sortino: '索提诺', trade_count: '交易笔数',
  win_rate: '胜率', annual_volatility: '年化波动',
}
function pct(v: any) { const n = Number(v); return Number.isFinite(n) ? (n * 100).toFixed(2) + '%' : '--' }
function num(v: any, d = 2) { const n = Number(v); return Number.isFinite(n) ? n.toFixed(d) : '--' }

async function run() {
  loading.value = true; err.value = ''; result.value = null
  try {
    result.value = await api.backtest({ ...form.value })
    await loadRuns()
  } catch (e) { err.value = errorMessage(e) }
  loading.value = false
}
async function loadRuns() {
  try { runs.value = await api.backtests() } catch { runs.value = [] }
}
async function loadPerf(rid?: string) {
  const id = rid || runs.value[0]?.run_id || result.value?.run_id
  if (!id) return
  try { perf.value = await api.performance(id) } catch (e) { err.value = errorMessage(e) }
}
async function loadSens() {
  try { sens.value = await api.sensitivity(form.value.code, form.value.start, form.value.end) }
  catch (e) { err.value = errorMessage(e) }
}
async function loadInd() {
  try { indData.value = await api.stockIndicators(indForm.value.code, indForm.value.name,
    indForm.value.period, 'day', 160) }
  catch (e) { err.value = errorMessage(e) }
}
function switchTab(t: string) {
  tab.value = t
  if (t === 'history' || t === 'report') { loadRuns(); if (t === 'report') loadPerf() }
  if (t === 'indicator' && !indData.value) loadInd()
}
function reportUrl(fmt: string) { return `/api/analytics/report/${perf.value?.run_id || ''}?format=${fmt}` }
onMounted(() => { loadRuns() })
</script>

<template>
  <div class="page">
    <div class="seg">
      <button :class="{ on: tab === 'backtest' }" @click="switchTab('backtest')">策略回测</button>
      <button :class="{ on: tab === 'report' }" @click="switchTab('report')">绩效报告</button>
      <button :class="{ on: tab === 'indicator' }" @click="switchTab('indicator')">指标研究</button>
      <button :class="{ on: tab === 'history' }" @click="switchTab('history')">历史记录</button>
    </div>

    <!-- 策略回测 -->
    <template v-if="tab === 'backtest'">
      <div class="sec-head"><i class="bar"></i><h3>策略研究</h3><span class="spacer"></span>
        <span class="more">A 股 T+1 / 100 股 / 涨跌停 / 费用滑点</span></div>
      <div class="seg scroll">
        <button v-for="s in strategies" :key="s.k" :class="{ on: form.strategy === s.k }"
                @click="form.strategy = s.k">{{ s.t }}</button>
      </div>
      <div class="form">
        <div class="fld"><label>标的代码</label><div class="ctl">
          <input type="text" v-model="form.code" maxlength="6" style="width:100px" /></div></div>
        <div class="fld"><label>回测区间</label><div class="ctl">
          <input type="date" v-model="form.start" style="width:120px" />
          <span class="muted">至</span><input type="date" v-model="form.end" style="width:120px" /></div></div>
        <div class="fld" v-if="form.strategy === 'ma_cross'"><label>快线 / 慢线</label><div class="ctl">
          <input type="number" v-model.number="form.fast" min="2" max="120" />
          <input type="number" v-model.number="form.slow" min="3" max="250" /></div></div>
        <div class="fld"><label>初始资金（元）</label><div class="ctl">
          <input type="number" v-model.number="form.initial_capital" step="10000" style="width:120px" /></div></div>
        <div class="fld"><label>手续费率</label><div class="ctl">
          <input type="number" v-model.number="form.fee_rate" step="0.0001" /></div></div>
        <div class="fld"><label>印花税率</label><div class="ctl">
          <input type="number" v-model.number="form.tax_rate" step="0.0001" /></div></div>
        <div class="fld"><label>滑点</label><div class="ctl">
          <input type="number" v-model.number="form.slippage" step="0.0001" /></div></div>
        <button class="btn-primary" :disabled="loading" @click="run">{{ loading ? '回测运行中…' : '运行量化回测' }}</button>
      </div>
      <div v-if="err" class="err">{{ err }}</div>

      <template v-if="result">
        <div class="gap"></div>
        <div class="sec-head"><i class="bar"></i><h3>回测结果</h3><span class="spacer"></span>
          <span class="more num">{{ result.run_id }}</span></div>
        <div class="metric-grid">
          <div class="m"><div class="k">总收益</div><div class="v num" :class="result.metrics.total_return>0?'up':'down'">{{ pct(result.metrics.total_return) }}</div></div>
          <div class="m"><div class="k">最大回撤</div><div class="v num down">{{ pct(result.metrics.max_drawdown) }}</div></div>
          <div class="m"><div class="k">夏普比率</div><div class="v num">{{ num(result.metrics.sharpe) }}</div></div>
          <div class="m"><div class="k">年化收益</div><div class="v num">{{ pct(result.metrics.annual_return) }}</div></div>
          <div class="m"><div class="k">交易笔数</div><div class="v num">{{ result.metrics.trade_count }}</div></div>
          <div class="m"><div class="k">胜率</div><div class="v num">{{ pct(result.metrics.win_rate) }}</div></div>
        </div>
        <div class="sec-head"><i class="bar"></i><h3>收益曲线</h3><span class="spacer"></span>
          <span class="more">{{ result.start_date }} ~ {{ result.end_date }}</span></div>
        <div class="chart-wrap"><MarketChart kind="equity" :equity="result.equity_curve || []" :height="190" /></div>
        <div class="chart-note">基于同花顺公开真实日K回测；样本内 {{ result.sample_split?.in_sample?.[0] }} ~ {{ result.sample_split?.in_sample?.[1] }}，样本外 {{ result.sample_split?.out_of_sample?.[0] }} ~ {{ result.sample_split?.out_of_sample?.[1] }}。</div>

        <div class="detail-row expandable" @click="openTrades = !openTrades">
          <div class="l"><b>交易明细（{{ (result.trades || []).length }} 笔）</b><span>{{ openTrades ? '收起 ∧' : '展开 ∨' }}</span></div>
        </div>
        <div v-if="openTrades" class="expand-body">
          <div v-for="(t, i) in (result.trades || [])" :key="i" class="l">
            <span>{{ t.date }} · {{ t.side }} {{ num(t.price) }} × {{ t.shares }} 股</span>
            <b>费用 {{ num(t.fee) }}</b>
          </div>
          <div v-if="!(result.trades || []).length" class="l"><span>{{ result.no_trade_reason || '区间内无成交' }}</span></div>
          <div v-for="(d, i) in (result.disclosures || []).slice(0, 6)" :key="'d'+i" class="l"><span>口径</span><b style="max-width:70%;text-align:right">{{ d }}</b></div>
        </div>
      </template>
    </template>

    <!-- 绩效报告 -->
    <template v-else-if="tab === 'report'">
      <div class="sec-head"><i class="bar"></i><h3>绩效分析</h3></div>
      <div class="form">
        <div class="fld"><label>选择回测记录</label><div class="ctl">
          <select v-model="selectedRun" @change="loadPerf(selectedRun)" style="max-width:180px">
            <option v-for="r in runs" :key="r.run_id" :value="r.run_id">{{ r.code }} · {{ r.strategy }} · {{ String(r.run_id).slice(0,8) }}</option>
          </select></div></div>
        <button class="btn-line" @click="loadPerf()">加载最新绩效</button>
      </div>
      <template v-if="perf">
        <div class="metric-grid">
          <div class="m"><div class="k">总收益</div><div class="v num" :class="perf.metrics.total_return>0?'up':'down'">{{ pct(perf.metrics.total_return) }}</div></div>
          <div class="m"><div class="k">最大回撤</div><div class="v num down">{{ pct(perf.metrics.max_drawdown || perf.metrics.qs_max_drawdown) }}</div></div>
          <div class="m"><div class="k">夏普比率</div><div class="v num">{{ num(perf.metrics.qs_sharpe ?? perf.metrics.sharpe) }}</div></div>
        </div>
        <div class="detail-row expandable" @click="openInd = !openInd">
          <div class="l"><b>绩效指标明细</b><span>{{ openInd ? '收起 ∧' : '展开 ∨' }}</span></div>
        </div>
        <div v-if="openInd" class="expand-body">
          <div v-for="(v, k) in perf.metrics" :key="k" class="l"><span>{{ metricLabels[k] || k }}</span><b class="num">{{ typeof v === 'number' ? num(v, 4) : v }}</b></div>
          <div v-for="(t, i) in (perf.trades || []).slice(0, 30)" :key="'t'+i" class="l">
            <span>{{ t.date }} {{ t.side }} {{ num(t.price) }}</span><b>{{ t.shares }} 股</b></div>
        </div>
        <div class="form" style="display:flex;gap:8px">
          <a class="btn-line" style="flex:1" :href="reportUrl('csv')" target="_blank">导出 CSV 报告</a>
          <a class="btn-line" style="flex:1" :href="reportUrl('html')" target="_blank">导出 HTML 报告</a>
        </div>
        <div class="tip">{{ perf.note || '' }}</div>
      </template>
      <div v-else class="empty">暂无绩效数据，请先在「策略回测」运行一次回测</div>
    </template>

    <!-- 指标研究 -->
    <template v-else-if="tab === 'indicator'">
      <div class="sec-head"><i class="bar"></i><h3>技术指标研究</h3></div>
      <div class="form">
        <div class="fld"><label>标的代码</label><div class="ctl">
          <input type="text" v-model="indForm.code" maxlength="6" style="width:100px" /></div></div>
        <div class="fld"><label>指标</label><div class="ctl">
          <select v-model="indForm.name"><option v-for="n in indNames" :key="n" :value="n">{{ n }}</option></select></div></div>
        <div class="fld"><label>参数周期</label><div class="ctl">
          <input type="number" v-model.number="indForm.period" min="2" max="200" /></div></div>
        <button class="btn-primary" @click="loadInd">计算指标序列</button>
      </div>
      <template v-if="indData">
        <div class="sec-head"><i class="bar"></i><h3>{{ indData.name }} 序列</h3><span class="spacer"></span>
          <span class="more">{{ indData.engine || '' }}</span></div>
        <div class="metric-grid">
          <div class="m"><div class="k">数据点</div><div class="v num">{{ (indData.dates || []).length }}</div></div>
          <div class="m"><div class="k">序列数</div><div class="v num">{{ Object.keys(indData).filter(k => !['code','name','period','kline_period','source','dates','engine','talib_available'].includes(k)).length }}</div></div>
          <div class="m"><div class="k">周期</div><div class="v num">{{ indData.period }}</div></div>
        </div>
        <div class="detail-row expandable" @click="openInd = !openInd">
          <div class="l"><b>最近 20 个数据点</b><span>{{ openInd ? '收起 ∧' : '展开 ∨' }}</span></div>
        </div>
        <div v-if="openInd" class="expand-body">
          <div v-for="(d, i) in [...(indData.dates || [])].slice(-20).reverse()" :key="d" class="l">
            <span>{{ d }}</span><b class="num">{{ Object.keys(indData).filter(k => Array.isArray(indData[k])).map(k => `${k} ${num(indData[k][indData.dates.length - 1 - i], 3)}`).join(' · ') }}</b>
          </div>
        </div>
        <div class="tip">来源：{{ indData.source }}；序列由真实日K本地计算，NaN 不用 0 填充。</div>
      </template>
    </template>

    <!-- 历史记录 -->
    <template v-else>
      <div class="sec-head"><i class="bar"></i><h3>历史回测记录</h3><span class="spacer"></span>
        <span class="more">{{ runs.length }} 条</span></div>
      <template v-if="runs.length">
        <div v-for="r in runs" :key="r.run_id">
          <div class="detail-row expandable" @click="openRun[r.run_id] = !openRun[r.run_id]">
            <div class="l"><b>{{ r.code }} · {{ r.strategy }}</b><span>{{ openRun[r.run_id] ? '收起 ∧' : '展开 ∨' }}</span></div>
            <div class="l"><span class="num">{{ String(r.run_id).slice(0, 10) }}</span>
              <b class="num" :class="(r.total_return||0)>0?'up':'down'">{{ r.total_return != null ? pct(r.total_return) : (r.metrics?.total_return != null ? pct(r.metrics.total_return) : '--') }}</b></div>
          </div>
          <div v-if="openRun[r.run_id]" class="expand-body">
            <div class="l"><span>运行 ID</span><b>{{ r.run_id }}</b></div>
            <div class="l"><span>策略 / 标的</span><b>{{ r.strategy }} / {{ r.code }}</b></div>
            <div class="l"><span>区间</span><b>{{ r.start_date || '--' }} ~ {{ r.end_date || '--' }}</b></div>
            <div v-for="(v, k) in (r.metrics || {})" :key="k" class="l"><span>{{ metricLabels[k] || k }}</span><b class="num">{{ typeof v === 'number' ? num(v, 4) : v }}</b></div>
            <div class="l"><span>创建时间</span><b>{{ r.created_at || r.updated_at || '--' }}</b></div>
          </div>
        </div>
      </template>
      <div v-else class="empty">暂无历史回测记录</div>
      <div class="gap"></div>
      <div class="sec-head"><i class="bar"></i><h3>参数敏感性（VectorBT）</h3></div>
      <div class="form"><button class="btn-line" @click="loadSens">计算参数网格</button></div>
      <div v-if="sens" class="expand-body">
        <div v-for="(g, i) in (sens.grid || []).slice(0, 20)" :key="i" class="l"><span>{{ JSON.stringify(g) }}</span></div>
        <div v-if="!(sens.grid || []).length" class="l"><span>{{ sens.note || '无结果' }}</span></div>
      </div>
    </template>
    <div v-if="err" class="err">{{ err }}</div>
    <div class="tip">回测基于同花顺公开真实日K，含 T+1、100 股整手、涨跌停、佣金、印花税与滑点；结果仅用于研究，不代表未来表现。</div>
  </div>
</template>
