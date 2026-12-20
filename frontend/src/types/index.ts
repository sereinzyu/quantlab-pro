export interface Quote {
  code: string; name: string; exchange: string; price: number; prev_close: number
  open: number; high: number; low: number; change: number; pct_change: number
  volume: number; amount: number; quote_time: string
  turnover_rate?: number | null; pe_ratio?: number | null
  total_market_cap?: number | null
  limit_up?: number | null; limit_down?: number | null
}
export interface Envelope<T = any> {
  ok: boolean; status: string; source: string; updated_at: string
  license_note: string; warnings: string[]; reason: string | null; data: T
  data_type?: string; date_range?: { start: string; end: string }
  public_display_allowed?: boolean
}
export interface DataManifest {
  environment: string; public_deploy: boolean; active_provider: string
  active_manifest: {
    name: string; role: string; data_type: string; source: string
    date_range: { start: string; end: string }
    public_display_allowed: boolean; license_note: string
    capabilities: Record<string, boolean>; universe_size: number
    updated_at?: string
  }
  providers: any[]
  isolation: Record<string, string>
  coverage?: any
}
export interface Bar {
  code: string; trade_date: string; open: number; close: number; high: number
  low: number; volume: number; amount: number | null; adjust: string; source?: string | null
}
export interface SearchResult { code: string; name: string; exchange: string; is_index: boolean }
export interface KlineRow {
  trade_date: string; open: number; high: number; low: number; close: number
  volume: number; amount: number; turnover_rate?: number | null
}
