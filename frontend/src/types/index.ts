export interface Quote {
  code: string; name: string; exchange: string; price: number; prev_close: number
  open: number; high: number; low: number; change: number; pct_change: number
  volume: number; amount: number; quote_time: string
  limit_up?: number | null; limit_down?: number | null
}
export interface Envelope<T = any> {
  ok: boolean; status: string; source: string; updated_at: string
  license_note: string; warnings: string[]; reason: string | null; data: T
}
export interface Bar {
  code: string; trade_date: string; open: number; close: number; high: number
  low: number; volume: number; amount: number | null; adjust: string; source: string | null
}
export interface SearchResult { code: string; name: string; exchange: string; is_index: boolean }
