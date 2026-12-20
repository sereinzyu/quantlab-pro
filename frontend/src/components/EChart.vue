<script setup lang="ts">
/** ECharts 浅色统一主题：背景、坐标轴、网格线、提示框、图例全部浅色；
 *  ResizeObserver 监听容器宽度，容器变化时真实 resize。 */
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'

const props = defineProps<{ option: any; height?: string }>()
const host = ref<HTMLElement | null>(null)
let inst: echarts.ECharts | null = null
let observer: ResizeObserver | null = null

/** 与 main.css 设计系统一致的浅色图表基础配置 */
const chartTheme = {
  textStyle: { color: '#3c4d68', fontFamily: 'Inter, PingFang SC, Microsoft YaHei, sans-serif' },
  axis: {
    axisLine: { lineStyle: { color: '#c8d6ea' } },
    axisLabel: { color: '#5b6b85' },
    axisTick: { lineStyle: { color: '#c8d6ea' } },
    splitLine: { lineStyle: { color: '#eef3f9' } },
  },
  tooltip: {
    backgroundColor: '#ffffff', borderColor: '#dde5f0', borderWidth: 1,
    textStyle: { color: '#1b2a41', fontSize: 12 },
    extraCssText: 'box-shadow:0 4px 16px rgba(24,48,88,.12);border-radius:8px;',
  },
  legend: { textStyle: { color: '#3c4d68' } },
}

function mergeOption(opt: any) {
  const axisBase = chartTheme.axis
  const fixAxis = (a: any) => ({ ...a,
    axisLine: a?.axisLine || axisBase.axisLine,
    axisLabel: a?.axisLabel || axisBase.axisLabel,
    axisTick: a?.axisTick || axisBase.axisTick,
    splitLine: a?.splitLine === undefined ? axisBase.splitLine : a.splitLine,
    nameTextStyle: a?.nameTextStyle || { color: '#5b6b85' },
  })
  const o: any = { ...opt }
  if (o.xAxis) o.xAxis = Array.isArray(o.xAxis) ? o.xAxis.map(fixAxis) : fixAxis(o.xAxis)
  if (o.yAxis) o.yAxis = Array.isArray(o.yAxis) ? o.yAxis.map(fixAxis) : fixAxis(o.yAxis)
  if (o.tooltip) o.tooltip = { ...chartTheme.tooltip, ...o.tooltip }
  if (o.legend) o.legend = { ...chartTheme.legend, ...o.legend }
  if (o.visualMap) o.visualMap = Array.isArray(o.visualMap)
    ? o.visualMap.map((v: any) => ({ ...v, textStyle: { color: '#5b6b85' } }))
    : { ...o.visualMap, textStyle: { color: '#5b6b85' } }
  return { backgroundColor: 'transparent', textStyle: chartTheme.textStyle, ...o }
}

function render() {
  if (!host.value) return
  inst = inst || echarts.init(host.value, undefined, { renderer: 'canvas' })
  inst.setOption(mergeOption(props.option || {}), true)
  inst.resize()
}
function resize() { inst?.resize() }
onMounted(() => {
  render()
  if (host.value && typeof ResizeObserver !== 'undefined') {
    observer = new ResizeObserver(resize)
    observer.observe(host.value)
  }
  window.addEventListener('resize', resize)
})
watch(() => props.option, render, { deep: true })
onBeforeUnmount(() => {
  observer?.disconnect(); observer = null
  window.removeEventListener('resize', resize)
  inst?.dispose(); inst = null
})
</script>
<template><div ref="host" class="echart-host" :style="{ height: height || '300px' }"></div></template>
<style scoped>
.echart-host { width: 100%; min-width: 0; overflow: hidden; }
</style>
