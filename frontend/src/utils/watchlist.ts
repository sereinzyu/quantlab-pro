/** 自选股本地存储（无需登录，数据保存在当前浏览器）。 */
const KEY = 'quantlab_watchlist_v1'
const DEFAULT = ['600519', '300750', '601318', '000858']

export function getWatchlist(): string[] {
  try {
    const raw = localStorage.getItem(KEY)
    if (raw === null) { localStorage.setItem(KEY, JSON.stringify(DEFAULT)); return [...DEFAULT] }
    const arr = JSON.parse(raw)
    return Array.isArray(arr) ? arr.filter(x => typeof x === 'string') : []
  } catch { return [...DEFAULT] }
}
export function isWatched(code: string): boolean { return getWatchlist().includes(code) }
export function toggleWatch(code: string): boolean {
  const arr = getWatchlist()
  const i = arr.indexOf(code)
  if (i >= 0) arr.splice(i, 1)
  else arr.unshift(code)
  try { localStorage.setItem(KEY, JSON.stringify(arr)) } catch { /* 忽略隐私模式限制 */ }
  return arr.includes(code)
}
