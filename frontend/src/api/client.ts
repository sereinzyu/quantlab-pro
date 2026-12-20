import axios from 'axios'
import type { Envelope, Bar, SearchResult, DataManifest, Quote } from '../types'

const http = axios.create({ baseURL: '/', timeout: 20000 })

export const api = {
  health: () => http.get('/api/health').then(r => r.data),
  providers: () => http.get('/api/system/providers').then(r => r.data),
  systemInfo: () => http.get('/api/system/info').then(r => r.data),
  // 行情
  indices: () => http.get<Envelope<Quote[]>>('/api/market/indices').then(r => r.data),
  overview: () => http.get<Envelope<any>>('/api/market/overview').then(r => r.data),
  marketStatus: () => http.get('/api/market/status').then(r => r.data),
  breadth: () => http.get('/api/market/breadth').then(r => r.data),
  rankings: (kind: string, limit = 10) =>
    http.get('/api/market/rankings', { params: { kind, limit } }).then(r => r.data),
  sectors: (kind: string, limit = 10) =>
    http.get('/api/market/sectors', { params: { kind, limit } }).then(r => r.data),
  universe: () => http.get('/api/market/universe').then(r => r.data),
  quotes: (codes?: string[]) =>
    http.get('/api/market/quotes', { params: { codes: codes?.join(',') || '' } }).then(r => r.data),
  search: (q: string) => http.get<SearchResult[]>('/api/stocks/search', { params: { q } }).then(r => r.data),
  quote: (code: string) => http.get<Envelope<any>>(`/api/stocks/${code}`).then(r => r.data),
  bars: (code: string, start?: string, end?: string, adjust = 'qfq') =>
    http.get<{ ok: boolean; count: number; data: Bar[]; source: string }>(`/api/stocks/${code}/bars`,
      { params: { start, end, adjust } }).then(r => r.data),
  // 个股详情与图表
  detail: (code: string) => http.get(`/api/stocks/${code}/detail`).then(r => r.data),
  minute: (code: string) => http.get(`/api/stocks/${code}/minute`).then(r => r.data),
  fiveDay: (code: string) => http.get(`/api/stocks/${code}/five-day`).then(r => r.data),
  kline: (code: string, period = 'day', limit = 160) =>
    http.get(`/api/stocks/${code}/kline`, { params: { period, limit } }).then(r => r.data),
  stockIndicators: (code: string, name: string, period = 14, klinePeriod = 'day', limit = 160) =>
    http.get(`/api/stocks/${code}/indicators`,
      { params: { name, period, kline_period: klinePeriod, limit } }).then(r => r.data),
  // 数据与量化
  dataStatus: () => http.get('/api/data/status').then(r => r.data),
  manifest: () => http.get<DataManifest>('/api/data/manifest').then(r => r.data),
  indicators: (code: string, name: string, params: Record<string, number | string> = {}) =>
    http.get('/api/indicators/series', { params: { code, name, ...params } }).then(r => r.data),
  indicatorList: () => http.get('/api/indicators/list').then(r => r.data),
  sensitivity: (code: string, start: string, end: string) =>
    http.get('/api/backtest/sensitivity', { params: { code, start, end } }).then(r => r.data),
  backtest: (payload: any) => http.post('/api/backtest/run', payload).then(r => r.data),
  backtests: () => http.get('/api/backtest/list').then(r => r.data?.runs ?? []),
  performance: (runId: string) => http.get(`/api/analytics/metrics/${runId}`).then(r => r.data),
  sentiment: () => http.get('/api/sentiment/overview').then(r => r.data),
}
export function errorMessage(e: any): string {
  const d = e?.response?.data
  return (d && (d.error || d.detail || d.reason)) || e?.message || '请求失败'
}
