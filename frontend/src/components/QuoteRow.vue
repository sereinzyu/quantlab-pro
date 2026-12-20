<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
const props = withDefaults(defineProps<{
  q: any; rank?: number | null; suffix?: string
}>(), { rank: null, suffix: '' })
const router = useRouter()
const pct = computed(() => Number(props.q?.pct_change ?? 0))
const cls = computed(() => pct.value > 0 ? 'u' : pct.value < 0 ? 'd' : 'f')
const px = computed(() => Number(props.q?.price ?? 0).toFixed(2))
const pctText = computed(() => (pct.value > 0 ? '+' : '') + pct.value.toFixed(2) + '%')
function open() { if (props.q?.code) router.push('/stock/' + props.q.code) }
</script>

<template>
  <div class="row" @click="open">
    <span v-if="rank != null" class="badge num" style="margin-right:8px;flex:none">{{ rank }}</span>
    <div class="grow col">
      <div class="name">{{ q?.name || '--' }}</div>
      <div class="code num">{{ q?.code || '--' }}<span v-if="suffix"> · {{ suffix }}</span></div>
    </div>
    <div class="px-cell num" :class="cls">{{ px }}</div>
    <div class="pct-cell num" :class="cls">{{ pctText }}</div>
  </div>
</template>
