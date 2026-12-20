import axios from 'axios'
import type { Envelope, Bar, SearchResult, DataManifest } from '../types'

const http = axios.create({ baseURL: '/', timeout: 15000 })

export const api = {
  health: () => http.get('/api/health').then(r => r.data),
  providers: () => http.get('/api/system/providers').then(r => r.data),
  systemInfo: () => http.get('/api/system/info').then(r => r.data),
  indices: () => http.get<Envelope<any>>('/api/market/indices').then(r => r.data),
  overview: () => http.get<Envelope<any>>('/api/market/overview').then(r => r.data),
  search: (q: string) => http.get<SearchResult[]>('/api/stocks/search', { params: { q } }).then(r => r.data),
  quote: (code: string) => http.get<Envelope<any>>(`/api/stocks/${code}`).then(r => r.data),
  bars: (code: string, start?: string, end?: string, adjust = 'qfq') =>
    http.get<{ ok: boolean; count: number; data: Bar[]; source: string }>(`/api/stocks/${code}/bars`,
      { params: { start, end, adjust } }).then(r => r.data),
  dataStatus: () => http.get('/api/data/status').then(r => r.data),
  manifest: () => http.get<DataManifest>('/api/data/manifest').then(r => r.data),
  indicators: (code: string, name: string, params: Record<string, number | string> = {}) =>
    http.get('/api/indicators/series', { params: { code, name, ...params } }).then(r => r.data),
  backtest: (payload: any) => http.post('/api/backtest/run', payload).then(r => r.data),
  // 后端返回 {"runs": [...]}；统一解包为数组，供绩效页与历史记录表格使用
  backtests: () => http.get('/api/backtest/list').then(r => r.data?.runs ?? []),
  performance: (runId: string) => http.get(`/api/analytics/metrics/${runId}`).then(r => r.data),
  sentiment: () => http.get('/api/sentiment/overview').then(r => r.data),
}
export function errorMessage(e: any): string {
  const d = e?.response?.data
  return (d && (d.error || d.detail || d.reason)) || e?.message || '请求失败'
}
