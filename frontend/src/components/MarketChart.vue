<script setup lang="ts">
import { onMounted, onBeforeUnmount, ref, watch, nextTick } from 'vue'
import * as echarts from 'echarts'
import type { KlineRow } from '../types'

const props = withDefaults(defineProps<{
  kind: 'minute' | 'fiveday' | 'kline' | 'equity'
  points?: any[]
  rows?: KlineRow[]
  prevClose?: number
  indicator?: string
  ma?: boolean
  equity?: any[]
  period?: string
  height?: number
}>(), {
  points: () => [], rows: () => [], prevClose: 0, indicator: 'MACD',
  ma: true, equity: () => [], period: 'day', height: 230,
})

const el = ref<HTMLDivElement | null>(null)
let chart: echarts.ECharts | null = null
let ro: ResizeObserver | null = null

const UP = '#e03127', DOWN = '#0f9d58', BLUE = '#2b6cd4'
const LINE = '#e8eaee', TEXT = '#98a1ae'
const MA_COLORS: Record<string, string> = { MA5: '#e8a13a', MA10: '#2b6cd4', MA20: '#9b59d0', MA60: '#12a5a5' }

function fnum(v: any, d = 2): string {
  const n = Number(v)
  return Number.isFinite(n) ? n.toFixed(d) : '--'
}
function sma(arr: number[], n: number): (number | null)[] {
  return arr.map((_, i) => i < n - 1 ? null :
    arr.slice(i - n + 1, i + 1).reduce((a, b) => a + b, 0) / n)
}
function ema(arr: number[], n: number): number[] {
  const k = 2 / (n + 1), out: number[] = []
  arr.forEach((v, i) => out.push(i ? v * k + out[i - 1] * (1 - k) : v))
  return out
}
function macd(close: number[]) {
  const dif = ema(close, 12).map((v, i) => v - ema(close, 26)[i])
  const dea = ema(dif, 9)
  return { dif, dea, hist: dif.map((v, i) => (v - dea[i]) * 2) }
}
function kdj(rows: KlineRow[]) {
  const k: number[] = [], d: number[] = [], j: number[] = []
  let pk = 50, pd = 50
  rows.forEach((r, i) => {
    const w = rows.slice(Math.max(0, i - 8), i + 1)
    const ll = Math.min(...w.map(x => x.low)), hh = Math.max(...w.map(x => x.high))
    const rsv = hh > ll ? (r.close - ll) / (hh - ll) * 100 : 50
    pk = rsv / 3 + pk * 2 / 3; pd = pk / 3 + pd * 2 / 3
    k.push(pk); d.push(pd); j.push(3 * pk - 2 * pd)
  })
  return { k, d, j }
}
function rsi(close: number[], n = 14) {
  let au = 0, ad = 0
  return close.map((v, i) => {
    if (!i) return 50
    const diff = v - close[i - 1]
    au = (Math.max(diff, 0) + au * (n - 1)) / n
    ad = (Math.max(-diff, 0) + ad * (n - 1)) / n
    return ad > 0 ? 100 - 100 / (1 + au / ad) : 50
  })
}

const axisBase = {
  axisLine: { lineStyle: { color: LINE } },
  axisTick: { show: false },
  splitLine: { lineStyle: { color: LINE, type: 'dashed' as const } },
  axisLabel: { color: TEXT, fontSize: 9 },
}

function minuteOption(): echarts.EChartsOption {
  const pts = props.points || []
  const times = pts.map(p => p.time)
  const prices = pts.map(p => Number(p.price))
  const avgs = pts.map(p => p.avg_price != null ? Number(p.avg_price) : null)
  const vols = pts.map(p => Number(p.volume) || 0)
  const pre = props.prevClose || (prices[0] ?? 0)
  const rising = (prices[prices.length - 1] ?? pre) >= pre
  const color = rising ? UP : DOWN
  const maxDev = Math.max(...prices.map(p => Math.abs(p - pre)), pre * 0.005, 0.01)
  return {
    animation: false,
    backgroundColor: '#fff',
    grid: [{ left: 8, right: 46, top: 8, height: '66%' },
           { left: 8, right: 46, top: '78%', height: '18%' }],
    tooltip: {
      trigger: 'axis', axisPointer: { type: 'cross', lineStyle: { color: '#98a1ae', width: 1 } },
      backgroundColor: 'rgba(255,255,255,.97)', borderColor: LINE, borderWidth: 1,
      textStyle: { color: '#1c2129', fontSize: 10 },
      formatter: (ps: any) => {
        const i = ps[0]?.dataIndex ?? 0
        return `${times[i]}<br/>价格 <b>${fnum(prices[i])}</b><br/>均价 <b>${fnum(avgs[i])}</b><br/>涨幅 <b style="color:${color}">${pre ? fnum((prices[i] - pre) / pre * 100) : '--'}%</b>`
      },
    },
    axisPointer: { link: [{ xAxisIndex: 'all' }] },
    xAxis: [
      { type: 'category', data: times, gridIndex: 0, boundaryGap: false, ...axisBase,
        splitLine: { show: false }, axisLabel: { color: TEXT, fontSize: 9, interval: Math.max(1, Math.floor(times.length / 4)) } },
      { type: 'category', data: times, gridIndex: 1, boundaryGap: false, ...axisBase,
        splitLine: { show: false }, axisLabel: { show: false } },
    ],
    yAxis: [
      { type: 'value', gridIndex: 0, min: pre - maxDev, max: pre + maxDev, position: 'right', ...axisBase,
        axisLabel: { color: TEXT, fontSize: 9, formatter: (v: number) => v.toFixed(2) },
        splitNumber: 4 },
      { type: 'value', gridIndex: 1, position: 'right', ...axisBase, axisLabel: { show: false }, splitLine: { show: false } },
    ],
    series: [
      { name: '价格', type: 'line', data: prices, showSymbol: false, smooth: false,
        lineStyle: { color, width: 1.5 },
        areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1,
          [{ offset: 0, color: rising ? 'rgba(224,49,39,.16)' : 'rgba(15,157,88,.16)' },
           { offset: 1, color: 'rgba(255,255,255,0)' }]) },
        markLine: { silent: true, symbol: 'none', label: { show: false },
          lineStyle: { color: '#c8cdd5', type: 'dashed', width: 1 }, data: [{ yAxis: pre }] } },
      { name: '均价', type: 'line', data: avgs, showSymbol: false, lineStyle: { color: '#e8a13a', width: 1 } },
      { name: '成交量', type: 'bar', xAxisIndex: 1, yAxisIndex: 1, data: vols,
        itemStyle: { color: (p: any) => (p.dataIndex > 0 && prices[p.dataIndex] < prices[p.dataIndex - 1] ? DOWN : UP) } },
    ],
  }
}

function fiveDayOption(): echarts.EChartsOption {
  const rows = props.rows || []
  const dates = rows.map(r => r.trade_date.slice(5))
  const closes = rows.map(r => r.close)
  const vols = rows.map(r => r.volume)
  const pre = props.prevClose || closes[0] || 0
  const color = (closes[closes.length - 1] ?? pre) >= pre ? UP : DOWN
  return {
    animation: false, backgroundColor: '#fff',
    grid: [{ left: 8, right: 46, top: 8, height: '66%' }, { left: 8, right: 46, top: '78%', height: '18%' }],
    tooltip: { trigger: 'axis', backgroundColor: 'rgba(255,255,255,.97)', borderColor: LINE,
      textStyle: { color: '#1c2129', fontSize: 10 },
      formatter: (ps: any) => { const i = ps[0]?.dataIndex ?? 0
        return `${dates[i]}<br/>收盘 <b>${fnum(closes[i])}</b><br/>成交量 <b>${fnum(vols[i], 0)}</b> 手` } },
    axisPointer: { link: [{ xAxisIndex: 'all' }] },
    xAxis: [
      { type: 'category', data: dates, gridIndex: 0, boundaryGap: false, ...axisBase, splitLine: { show: false } },
      { type: 'category', data: dates, gridIndex: 1, boundaryGap: false, ...axisBase,
        splitLine: { show: false }, axisLabel: { show: false } },
    ],
    yAxis: [
      { type: 'value', gridIndex: 0, scale: true, position: 'right', ...axisBase, splitNumber: 4 },
      { type: 'value', gridIndex: 1, position: 'right', ...axisBase, axisLabel: { show: false }, splitLine: { show: false } },
    ],
    series: [
      { type: 'line', data: closes, showSymbol: false, lineStyle: { color, width: 1.6 },
        areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1,
          [{ offset: 0, color: color === UP ? 'rgba(224,49,39,.16)' : 'rgba(15,157,88,.16)' },
           { offset: 1, color: 'rgba(255,255,255,0)' }]) } },
      { type: 'bar', xAxisIndex: 1, yAxisIndex: 1, data: vols,
        itemStyle: { color: (p: any) => (rows[p.dataIndex]?.close ?? 0) >= (rows[p.dataIndex]?.open ?? 0) ? UP : DOWN } },
    ],
  }
}

function klineOption(): echarts.EChartsOption {
  const rows = props.rows || []
  const dates = rows.map(r => r.trade_date.slice(5))
  const ohlc = rows.map(r => [r.open, r.close, r.low, r.high])
  const vols = rows.map(r => r.volume)
  const closes = rows.map(r => r.close)
  const series: any[] = [
    { name: 'K线', type: 'candlestick', data: ohlc,
      itemStyle: { color: UP, color0: DOWN, borderColor: UP, borderColor0: DOWN } },
  ]
  if (props.ma) {
    for (const n of [5, 10, 20, 60]) {
      const key = `MA${n}`
      series.push({ name: key, type: 'line', data: sma(closes, n), showSymbol: false,
        lineStyle: { color: MA_COLORS[key], width: 1 }, connectNulls: false })
    }
  }
  series.push({ name: '成交量', type: 'bar', xAxisIndex: 1, yAxisIndex: 1, data: vols,
    itemStyle: { color: (p: any) => (rows[p.dataIndex]?.close ?? 0) >= (rows[p.dataIndex]?.open ?? 0) ? UP : DOWN } })
  const ind = (props.indicator || 'MACD').toUpperCase()
  if (ind === 'MACD') {
    const m = macd(closes)
    series.push({ name: 'DIF', type: 'line', xAxisIndex: 2, yAxisIndex: 2, data: m.dif,
      showSymbol: false, lineStyle: { color: BLUE, width: 1 } })
    series.push({ name: 'DEA', type: 'line', xAxisIndex: 2, yAxisIndex: 2, data: m.dea,
      showSymbol: false, lineStyle: { color: '#e8a13a', width: 1 } })
    series.push({ name: 'MACD', type: 'bar', xAxisIndex: 2, yAxisIndex: 2, data: m.hist,
      itemStyle: { color: (p: any) => (p.value ?? 0) >= 0 ? UP : DOWN } })
  } else if (ind === 'KDJ') {
    const k = kdj(rows)
    for (const [nm, arr, c] of [['K', k.k, BLUE], ['D', k.d, '#e8a13a'], ['J', k.j, '#9b59d0']] as const)
      series.push({ name: nm, type: 'line', xAxisIndex: 2, yAxisIndex: 2, data: arr,
        showSymbol: false, lineStyle: { color: c, width: 1 } })
  } else if (ind === 'RSI') {
    series.push({ name: 'RSI', type: 'line', xAxisIndex: 2, yAxisIndex: 2, data: rsi(closes),
      showSymbol: false, lineStyle: { color: BLUE, width: 1.2 } })
  }
  const showLast = Math.min(rows.length, 60)
  return {
    animation: false, backgroundColor: '#fff',
    grid: [{ left: 8, right: 46, top: 8, height: '52%' },
           { left: 8, right: 46, top: '64%', height: '13%' },
           { left: 8, right: 46, top: '80%', height: '16%' }],
    tooltip: { trigger: 'axis', axisPointer: { type: 'cross', lineStyle: { color: '#98a1ae', width: 1 } },
      backgroundColor: 'rgba(255,255,255,.97)', borderColor: LINE, borderWidth: 1,
      textStyle: { color: '#1c2129', fontSize: 10 },
      formatter: (ps: any) => {
        const i = ps[0]?.dataIndex ?? 0, r = rows[i]
        if (!r) return ''
        const pct = r.close && rows[i - 1] ? (r.close / rows[i - 1].close - 1) * 100 : 0
        return `${r.trade_date}<br/>开 ${fnum(r.open)}　高 ${fnum(r.high)}<br/>低 ${fnum(r.low)}　收 <b>${fnum(r.close)}</b><br/>涨跌 <b style="color:${pct >= 0 ? UP : DOWN}">${fnum(pct)}%</b><br/>量 ${fnum(r.volume, 0)} 手`
      } },
    axisPointer: { link: [{ xAxisIndex: 'all' }] },
    xAxis: [0, 1, 2].map(i => ({ type: 'category', data: dates, gridIndex: i, boundaryGap: true,
      ...axisBase, splitLine: { show: false },
      axisLabel: { show: i === 2, color: TEXT, fontSize: 9, interval: Math.max(1, Math.floor(showLast / 4)) } })),
    yAxis: [
      { type: 'value', gridIndex: 0, scale: true, position: 'right', ...axisBase, splitNumber: 4 },
      { type: 'value', gridIndex: 1, position: 'right', ...axisBase, axisLabel: { show: false }, splitLine: { show: false } },
      { type: 'value', gridIndex: 2, scale: true, position: 'right', ...axisBase, splitNumber: 2 },
    ],
    dataZoom: [{ type: 'inside', xAxisIndex: [0, 1, 2], start: Math.max(0, 100 - showLast / Math.max(rows.length, 1) * 100), end: 100,
      zoomOnMouseWheel: false, moveOnMouseWheel: false, moveOnMouseMove: false }],
    series,
  }
}

function equityOption(): echarts.EChartsOption {
  const eq = props.equity || []
  const dates = eq.map((p: any) => p.date || p.trade_date || '')
  const vals = eq.map((p: any) => Number(p.value ?? p.equity ?? p.nav ?? 0))
  return {
    animation: false, backgroundColor: '#fff',
    grid: { left: 8, right: 44, top: 10, bottom: 20 },
    tooltip: { trigger: 'axis', backgroundColor: 'rgba(255,255,255,.97)', borderColor: LINE,
      textStyle: { color: '#1c2129', fontSize: 10 } },
    xAxis: { type: 'category', data: dates, boundaryGap: false, ...axisBase, splitLine: { show: false },
      axisLabel: { color: TEXT, fontSize: 9, interval: Math.max(1, Math.floor(dates.length / 4)) } },
    yAxis: { type: 'value', scale: true, position: 'right', ...axisBase, splitNumber: 4 },
    series: [{ type: 'line', data: vals, showSymbol: false, lineStyle: { color: BLUE, width: 1.8 },
      areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1,
        [{ offset: 0, color: 'rgba(43,108,212,.18)' }, { offset: 1, color: 'rgba(255,255,255,0)' }]) } }],
  }
}

function render() {
  if (!chart) return
  let opt: echarts.EChartsOption
  if (props.kind === 'minute') opt = minuteOption()
  else if (props.kind === 'fiveday') opt = fiveDayOption()
  else if (props.kind === 'equity') opt = equityOption()
  else opt = klineOption()
  chart.setOption(opt, true)
}

onMounted(async () => {
  await nextTick()
  if (!el.value) return
  chart = echarts.init(el.value, undefined, { renderer: 'canvas' })
  render()
  ro = new ResizeObserver(() => chart?.resize())
  ro.observe(el.value)
})
watch(() => [props.kind, props.points, props.rows, props.indicator, props.ma, props.equity, props.period],
  () => render(), { deep: false })
onBeforeUnmount(() => { ro?.disconnect(); chart?.dispose(); chart = null })
</script>

<template>
  <div ref="el" class="chart" :style="{ height: height + 'px' }" />
</template>
