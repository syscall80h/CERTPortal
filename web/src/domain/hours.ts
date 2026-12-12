import { formatHours } from './format'

const RATE_LABELS: Record<string, string> = {
  '1': 'office hours ×1',
  '1.2': 'evening ×1.2',
  '1.5': 'night ×1.5',
  '2': 'Sunday or holiday ×2',
}

/** "2h office hours ×1 + 1h evening ×1.2" from minutes per coefficient. */
export function describeBreakdown(breakdown: Record<string, number>): string {
  return Object.entries(breakdown)
    .sort(([a], [b]) => Number(a) - Number(b))
    .map(([rate, minutes]) => `${formatHours(minutes / 60)} ${RATE_LABELS[rate] ?? `×${rate}`}`)
    .join(' + ')
}
