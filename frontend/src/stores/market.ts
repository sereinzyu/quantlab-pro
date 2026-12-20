import { defineStore } from 'pinia'
import { api } from '../api/client'
import type { Quote, DataManifest } from '../types'

export const useMarketStore = defineStore('market', {
  state: () => ({
    indices: [] as Quote[], source: '', updatedAt: '', status: '',
    loading: false, error: '', provider: '', manifest: null as DataManifest | null,
  }),
  getters: {
    isSimulated: (s) => s.status === 'synthetic_demo' ||
      s.manifest?.active_manifest?.data_type === 'simulated_ohlcv',
    dataTypeLabel: (s) => ({
      simulated_ohlcv: '模拟数据（非真实行情）',
      real_market_quotes: '真实行情',
      open_benchmark_dataset: '开放基准数据集',
      local_research_snapshot: '本地研究数据',
      none: '无数据',
    } as Record<string, string>)[s.manifest?.active_manifest?.data_type || s.status] || s.status || '—',
    rangeLabel: (s) => {
      const r = s.manifest?.active_manifest?.date_range
      return r?.start ? `${r.start} ~ ${r.end}` : '—'
    },
  },
  actions: {
    async loadIndices() {
      this.loading = true; this.error = ''
      try {
        const env = await api.indices()
        if (env.ok) { this.indices = env.data || []; this.status = env.status }
        else { this.error = env.reason || '行情不可用' }
        this.source = env.source; this.updatedAt = env.updated_at
        const p = await api.providers().catch(() => null)
        this.provider = p?.active || ''
      } catch (e: any) { this.error = e?.message || '行情加载失败' }
      finally { this.loading = false }
    },
    async loadMeta() {
      try {
        this.manifest = await api.manifest()
        const m = this.manifest?.active_manifest
        if (m) {
          this.source = this.source || m.source
          this.updatedAt = this.updatedAt || m.updated_at || ''
        }
      } catch { /* 标注不可用时不阻塞页面 */ }
    },
  },
})
