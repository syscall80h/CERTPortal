import { describe, expect, it } from 'vitest'
import { PALETTE, contrastRatio } from './palette'
import { isoWeek, rectangle, weekdaysOf } from './planning'

describe('task palette', () => {
  it.each(Object.entries(PALETTE))('%s keeps a 4.5:1 text contrast', (_key, colour) => {
    expect(contrastRatio(colour.bg, colour.fg)).toBeGreaterThanOrEqual(4.5)
  })
})

describe('planning days', () => {
  it('lists the weekdays of a year', () => {
    const days = weekdaysOf(2026)
    expect(days).toHaveLength(261)
    expect(days[0]).toMatchObject({ iso: '2026-01-01', week: 1, isMonday: false })
    expect(days.find((day) => day.iso === '2026-12-14')).toMatchObject({ isMonday: true, week: 51 })
    expect(days.some((day) => day.iso === '2026-12-12')).toBe(false)
  })

  it('numbers weeks the ISO way across year ends', () => {
    expect(isoWeek(new Date(2026, 11, 31))).toBe(53)
    expect(isoWeek(new Date(2027, 0, 1))).toBe(53)
    expect(isoWeek(new Date(2027, 0, 4))).toBe(1)
  })

  it('normalises a selection rectangle', () => {
    expect(rectangle({ row: 5, col: 1 }, { row: 2, col: 3 })).toEqual({ rows: [2, 5], cols: [1, 3] })
  })
})
