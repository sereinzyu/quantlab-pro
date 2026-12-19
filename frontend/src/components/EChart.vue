<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'
const props = defineProps<{ option: any; height?: string }>()
const host = ref<HTMLElement | null>(null)
let inst: echarts.ECharts | null = null
function render() {
  if (!host.value) return
  inst = inst || echarts.init(host.value, undefined, { renderer: 'canvas' })
  inst.setOption({ backgroundColor: 'transparent', textStyle: { color: '#8ba0bd' }, ...props.option }, true)
}
onMounted(() => { render(); window.addEventListener('resize', resize) })
function resize() { inst?.resize() }
watch(() => props.option, render, { deep: true })
onBeforeUnmount(() => { window.removeEventListener('resize', resize); inst?.dispose(); inst = null })
</script>
<template><div ref="host" :style="{ width: '100%', height: height || '300px' }"></div></template>
