<script setup lang="ts">
/** 全站统一数据披露条：来源、数据类型、时间范围、更新时间、授权与隔离状态。 */
import { computed, ref } from 'vue'
import { useMarketStore } from '../stores/market'

const store = useMarketStore()
const expanded = ref(false)
const m = computed(() => store.manifest?.active_manifest || null)
const simulated = computed(() => store.isSimulated)
const typeLabel = computed(() => ({
  simulated_ohlcv: '模拟数据（非真实行情）',
  real_market_quotes: '真实行情',
  open_benchmark_dataset: '开放基准数据集',
  local_research_snapshot: '本地研究数据',
  none: '无数据',
} as Record<string, string>)[m.value?.data_type] || m.value?.data_type || '加载中')
</script>

<template>
  <div class="notice-bar" :class="{ sim: simulated }">
    <span class="badge" :class="{ sim: simulated }">
      {{ simulated ? '模拟数据 · 非真实行情' : (typeLabel || '数据状态') }}
    </span>
    <span class="meta">来源：{{ m?.source || store.source || '—' }}</span>
    <span class="meta">类型：{{ typeLabel }}</span>
    <span class="meta">范围：{{ m?.date_range?.start || '—' }} ~ {{ m?.date_range?.end || '—' }}</span>
    <span class="meta">更新：{{ m?.updated_at || store.updatedAt || '—' }}</span>
    <button class="detail" @click="expanded = !expanded">{{ expanded ? '收起' : '授权详情' }}</button>
    <div v-if="expanded" class="detail-body">
      <p><b>授权说明：</b>{{ m?.license_note || '—' }}</p>
      <p><b>公开展示：</b>{{ m?.public_display_allowed ? '允许（已明确标注）' : '不允许（仅本地研究）' }}</p>
      <p><b>数据隔离：</b>{{ store.manifest?.isolation?.rule || '—' }}</p>
      <p class="warn" v-if="simulated">
        本站公网演示使用固定随机种子生成的模拟 OHLCV 数据集，价格、成交量与指数点位均为算法生成，
        不代表任何真实证券，不得用于投资依据；真实市场统计类指标明确标注为不可用。
      </p>
    </div>
  </div>
</template>

<style scoped>
.notice-bar { display: flex; align-items: center; gap: 8px 14px; flex-wrap: wrap;
  background: var(--accent-soft); border: 1px solid var(--accent-line);
  border-radius: var(--radius-sm); padding: 8px 12px; margin-bottom: 12px;
  font-size: 11px; color: var(--fg-2); line-height: 1.6; min-width: 0; }
.notice-bar.sim { background: var(--warn-soft); border-color: var(--warn-line); }
.badge { flex: 0 0 auto; font-weight: 700; color: var(--accent-hover); font-size: 11px; }
.badge.sim { color: var(--warn); }
.meta { color: var(--fg-2); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  max-width: min(340px, 100%); }
.detail { margin-left: auto; flex: 0 0 auto; background: #fff; border: 1px solid var(--line-strong);
  color: var(--accent); border-radius: var(--radius-sm); padding: 2px 8px; font-size: 11px;
  cursor: pointer; }
.detail:hover { border-color: var(--accent); }
.detail-body { flex: 1 0 100%; border-top: 1px dashed var(--line-strong); margin-top: 4px;
  padding-top: 8px; color: var(--fg-2); }
.detail-body p { margin: 0 0 4px; white-space: normal; }
.detail-body .warn { color: var(--warn); }
@media (max-width: 767px) {
  .notice-bar { font-size: 10px; gap: 4px 10px; }
  .meta { max-width: 100%; }
  .detail { margin-left: 0; }
}
</style>
