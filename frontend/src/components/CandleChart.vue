<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { createChart, CandlestickSeries, HistogramSeries, LineSeries, createSeriesMarkers,
  type IChartApi, type ISeriesApi, type UTCTimestamp } from 'lightweight-charts'
import type { Bar } from '../types'

const props = defineProps<{ bars: Bar[]; overlays?: Record<string, (number | null)[]> }>()
const host = ref<HTMLElement | null>(null)
let chart: IChartApi | null = null
let candle: ISeriesApi<'Candlestick'> | null = null
let volume: ISeriesApi<'Histogram'> | null = null

function render() {
  if (!host.value) return
  if (chart) { chart.remove(); chart = null }
  chart = createChart(host.value, {
    layout: { background: { color: '#131c29' }, textColor: '#8ba0bd', fontSize: 11 },
    grid: { vertLines: { color: '#1d2a3d' }, horzLines: { color: '#1d2a3d' } },
    rightPriceScale: { borderColor: '#22304a' }, timeScale: { borderColor: '#22304a' },
    crosshair: { mode: 0 }, autoSize: true,
  })
  candle = chart.addSeries(CandlestickSeries, {
    upColor: '#f0454b', downColor: '#21b07a', borderUpColor: '#f0454b',
    borderDownColor: '#21b07a', wickUpColor: '#f0454b', wickDownColor: '#21b07a',
  })
  volume = chart.addSeries(HistogramSeries, { priceScaleId: '', priceFormat: { type: 'volume' } })
  volume.priceScale().applyOptions({ scaleMargins: { top: 0.82, bottom: 0 } })
  const t = (d: string) => Math.floor(new Date(d + 'T00:00:00Z').getTime() / 1000) as UTCTimestamp
  candle.setData(props.bars.map(b => ({ time: t(b.trade_date), open: b.open, high: b.high,
    low: b.low, close: b.close })))
  volume.setData(props.bars.map(b => ({ time: t(b.trade_date), value: b.volume,
    color: b.close >= b.open ? 'rgba(240,69,75,.5)' : 'rgba(33,176,122,.5)' })))
  if (props.overlays) {
    for (const [name, arr] of Object.entries(props.overlays)) {
      const s = chart.addSeries(LineSeries, { lineWidth: 1, color: name.includes('MA') ? '#e8b339' : '#4a9eff',
        priceLineVisible: false, lastValueVisible: false })
      s.setData(props.bars.map((b, i) => ({ time: t(b.trade_date), value: arr[i] ?? undefined as any }))
        .filter(p => p.value !== undefined) as any)
    }
  }
  chart.timeScale().fitContent()
}
onMounted(render)
watch(() => [props.bars, props.overlays], render)
onBeforeUnmount(() => { chart?.remove(); chart = null })
</script>
<template><div ref="host" style="width:100%;height:420px"></div></template>
