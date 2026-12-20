<script setup lang="ts">
/** 浅色主题 K 线：Lightweight Charts 背景/坐标轴/网格/十字光标统一浅色；
 *  ResizeObserver 按容器宽度动态调整，避免手机端图表溢出或看不清。 */
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { createChart, CandlestickSeries, HistogramSeries, LineSeries,
  type IChartApi, type ISeriesApi, type UTCTimestamp } from 'lightweight-charts'
import type { Bar } from '../types'

const props = defineProps<{ bars: Bar[]; overlays?: Record<string, (number | null)[]> }>()
const host = ref<HTMLElement | null>(null)
let chart: IChartApi | null = null
let observer: ResizeObserver | null = null

const UP = '#d92b2b'
const DOWN = '#0f9d63'
const LINE = '#e4ebf5'
const TEXT = '#5b6b85'

function render() {
  if (!host.value || !props.bars.length) return
  if (chart) { chart.remove(); chart = null }
  const w = Math.max(host.value.clientWidth, 240)
  const h = Math.max(host.value.clientHeight, 220)
  chart = createChart(host.value, {
    width: w, height: h, autoSize: true,
    layout: { background: { color: '#ffffff' }, textColor: TEXT, fontSize: 11,
              attributionLogo: false },
    grid: { vertLines: { color: LINE }, horzLines: { color: LINE } },
    rightPriceScale: { borderColor: '#dde5f0', scaleMargins: { top: 0.08, bottom: 0.22 } },
    timeScale: { borderColor: '#dde5f0', timeVisible: false },
    crosshair: { mode: 0,
      vertLine: { color: '#9bb4d4', width: 1, style: 3, labelBackgroundColor: '#2768d2' },
      horzLine: { color: '#9bb4d4', width: 1, style: 3, labelBackgroundColor: '#2768d2' } },
    localization: { priceFormatter: (p: number) => p.toFixed(2) },
  })
  const candle: ISeriesApi<'Candlestick'> = chart.addSeries(CandlestickSeries, {
    upColor: UP, downColor: DOWN, borderUpColor: UP, borderDownColor: DOWN,
    wickUpColor: UP, wickDownColor: DOWN,
  })
  const volume: ISeriesApi<'Histogram'> = chart.addSeries(HistogramSeries,
    { priceScaleId: '', priceFormat: { type: 'volume' } })
  volume.priceScale().applyOptions({ scaleMargins: { top: 0.82, bottom: 0 } })
  const t = (d: string) => Math.floor(new Date(d + 'T00:00:00Z').getTime() / 1000) as UTCTimestamp
  candle.setData(props.bars.map(b => ({ time: t(b.trade_date), open: b.open, high: b.high,
    low: b.low, close: b.close })))
  volume.setData(props.bars.map(b => ({ time: t(b.trade_date), value: b.volume,
    color: b.close >= b.open ? 'rgba(217,43,43,.45)' : 'rgba(15,157,99,.45)' })))
  if (props.overlays) {
    for (const [name, arr] of Object.entries(props.overlays)) {
      const s = chart.addSeries(LineSeries, { lineWidth: 1,
        color: name.includes('MA') ? '#e0932f' : '#2768d2',
        priceLineVisible: false, lastValueVisible: false })
      s.setData(props.bars.map((b, i) => ({ time: t(b.trade_date), value: arr[i] ?? undefined as any }))
        .filter(p => p.value !== undefined) as any)
    }
  }
  chart.timeScale().fitContent()
}

function resize() {
  if (!chart || !host.value) return
  chart.applyOptions({ width: Math.max(host.value.clientWidth, 240),
                       height: Math.max(host.value.clientHeight, 220) })
}

onMounted(() => {
  render()
  if (host.value && typeof ResizeObserver !== 'undefined') {
    observer = new ResizeObserver(resize)
    observer.observe(host.value)
  }
  window.addEventListener('resize', resize)
})
watch(() => [props.bars, props.overlays], render)
onBeforeUnmount(() => {
  observer?.disconnect(); observer = null
  window.removeEventListener('resize', resize)
  chart?.remove(); chart = null
})
</script>
<template><div ref="host" class="candle-host"></div></template>
<style scoped>
.candle-host { width: 100%; height: 420px; min-width: 0; }
@media (max-width: 767px) { .candle-host { height: 320px; } }
@media (max-width: 900px) and (orientation: landscape) and (max-height: 500px) {
  .candle-host { height: 260px; }
}
</style>
