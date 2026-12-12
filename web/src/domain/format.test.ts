import { describe, expect, it } from 'vitest'
import { formatHours, formatRelative } from './format'
import { hoursTone, initials } from './incident'

const now = new Date(2026, 8, 11, 14, 20)

function at(days: number, hours: number, minutes: number): string {
  return new Date(2026, 8, 11 - days, hours, minutes).toISOString()
}

describe('formatRelative', () => {
  it.each([
    [at(0, 14, 20), 'just now'],
    [at(0, 14, 8), '12 min ago'],
    [at(0, 11, 20), '3 h ago'],
    [at(1, 18, 24), 'yesterday, 18:24'],
    [at(2, 10, 15), '2 days ago'],
  ])('%s → %s', (iso, expected) => {
    expect(formatRelative(iso, now)).toBe(expected)
  })
})

describe('formatHours', () => {
  it('groups thousands', () => {
    expect(formatHours(1071)).toBe('1,071h')
  })
})

describe('hoursTone', () => {
  it.each([
    [64, 'ok'],
    [65, 'warn'],
    [89, 'warn'],
    [90, 'over'],
  ])('%i%% → %s', (percent, tone) => {
    expect(hoursTone(percent)).toBe(tone)
  })
})

describe('initials', () => {
  it('reads initials from abbreviated names', () => {
    expect(initials('M. Ferrand')).toBe('MF')
    expect(initials('K. Oyelaran')).toBe('KO')
  })
})

describe('describeBreakdown', () => {
  it('lists the rates in order', async () => {
    const { describeBreakdown } = await import('./hours')
    expect(describeBreakdown({ '1.5': 60, '1': 90 })).toBe('1.5h office hours ×1 + 1h night ×1.5')
  })
})
