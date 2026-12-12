import { isoDate } from './format'

export interface PlanningDay {
  iso: string
  /** Monday starts a new week block. */
  isMonday: boolean
  week: number
  label: string
}

const dayLabel = new Intl.DateTimeFormat('en-GB', { weekday: 'short', day: '2-digit', month: '2-digit' })

/** ISO 8601 week number. */
export function isoWeek(date: Date): number {
  const target = new Date(Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()))
  const weekday = target.getUTCDay() || 7
  target.setUTCDate(target.getUTCDate() + 4 - weekday)
  const yearStart = new Date(Date.UTC(target.getUTCFullYear(), 0, 1))
  return Math.ceil(((target.getTime() - yearStart.getTime()) / 86_400_000 + 1) / 7)
}

/** Monday to Friday of the year, in order. */
export function weekdaysOf(year: number): PlanningDay[] {
  const days: PlanningDay[] = []
  for (let date = new Date(year, 0, 1); date.getFullYear() === year; date = new Date(year, date.getMonth(), date.getDate() + 1)) {
    const weekday = date.getDay()
    if (weekday === 0 || weekday === 6) continue
    days.push({ iso: isoDate(date), isMonday: weekday === 1, week: isoWeek(date), label: dayLabel.format(date).replace(',', '') })
  }
  return days
}

export function cellKey(userId: number, day: string): string {
  return `${userId}:${day}`
}

export interface GridPoint {
  row: number
  col: number
}

/** Rows and columns covered by the rectangle between two corners. */
export function rectangle(a: GridPoint, b: GridPoint): { rows: [number, number]; cols: [number, number] } {
  return {
    rows: [Math.min(a.row, b.row), Math.max(a.row, b.row)],
    cols: [Math.min(a.col, b.col), Math.max(a.col, b.col)],
  }
}
