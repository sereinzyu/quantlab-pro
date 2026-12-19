<script setup lang="ts">
defineProps<{ loading?: boolean; error?: string; empty?: boolean; emptyText?: string; note?: string }>()
</script>
<template>
  <div v-if="loading" class="state">加载中…</div>
  <div v-else-if="error" class="state bad">加载失败：{{ error }}</div>
  <div v-else-if="empty" class="state">{{ emptyText || '暂无数据' }}<span v-if="note"> · {{ note }}</span></div>
  <slot v-else />
</template>
<style scoped>
.state { padding: 28px; text-align: center; color: var(--muted); background: var(--panel);
  border: 1px dashed var(--line); border-radius: 8px; }
.state.bad { color: #ffb4b4; border-color: #6b2b32; }
</style>
