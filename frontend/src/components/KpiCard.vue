<script setup lang="ts">
defineProps<{ label: string; value: string | number; delta?: number; unit?: string; hint?: string }>()
</script>
<template>
  <div class="panel kpi">
    <div class="muted">{{ label }}</div>
    <div class="val mono" :class="{ up: (delta ?? 0) > 0, down: (delta ?? 0) < 0 }">
      {{ value }}<small v-if="unit"> {{ unit }}</small>
    </div>
    <div class="hint muted">{{ hint || (delta === undefined ? '—' : `${delta >= 0 ? '+' : ''}${delta.toFixed(2)}%`) }}</div>
  </div>
</template>
<style scoped>
.kpi { padding: 14px; }
.val { font-size: 22px; font-weight: 600; margin: 6px 0 4px; }
.val small { font-size: 11px; font-weight: 400; }
.hint { font-size: 11px; }
</style>
