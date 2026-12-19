import { defineStore } from 'pinia'
import { api } from '../api/client'
import type { Quote } from '../types'

export const useMarketStore = defineStore('market', {
  state: () => ({
    indices: [] as Quote[], source: '', updatedAt: '', status: '',
    loading: false, error: '', provider: '',
  }),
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
  },
})
