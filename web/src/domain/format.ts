const numberFormat = new Intl.NumberFormat('en-GB', { maximumFractionDigits: 2 })
const dateFormat = new Intl.DateTimeFormat('en-GB', { day: '2-digit', month: 'short', year: 'numeric' })
const timeFormat = new Intl.DateTimeFormat('en-GB', { hour: '2-digit', minute: '2-digit' })
const dayTimeFormat = new Intl.DateTimeFormat('en-GB', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' })

export function formatHours(hours: number): string {
  return `${numberFormat.format(hours)}h`
}

export function formatDate(iso: string): string {
  return dateFormat.format(new Date(iso))
}

export function formatDayTime(iso: string): string {
  return dayTimeFormat.format(new Date(iso)).replace(',', ' ·')
}

/** "just now", "12 min ago", "3 h ago", "yesterday, 18:24", "2 days ago". */
export function formatRelative(iso: string, now: Date = new Date()): string {
  const then = new Date(iso)
  const minutes = Math.round((now.getTime() - then.getTime()) / 60_000)
  if (minutes < 1) return 'just now'
  if (minutes < 60) return `${minutes} min ago`
  const startOfToday = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime()
  if (then.getTime() >= startOfToday) return `${Math.round(minutes / 60)} h ago`
  if (then.getTime() >= startOfToday - 86_400_000) return `yesterday, ${timeFormat.format(then)}`
  const days = Math.max(2, Math.ceil((startOfToday - then.getTime()) / 86_400_000))
  return `${days} days ago`
}

export function minutesSince(iso: string, now: Date = new Date()): number {
  return Math.max(0, Math.round((now.getTime() - new Date(iso).getTime()) / 60_000))
}

/** Local date as YYYY-MM-DD. */
export function isoDate(date: Date): string {
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${date.getFullYear()}-${month}-${day}`
}

export function todayIso(): string {
  return isoDate(new Date())
}
