/** Task colours. Keys match the API palette; every pair keeps a text contrast of at least 4.5:1. */
export const PALETTE = {
  red: { bg: '#c62828', fg: '#ffffff', label: 'Red' },
  orange: { bg: '#f59e0b', fg: '#2b1700', label: 'Orange' },
  amber: { bg: '#fcd34d', fg: '#3b2a00', label: 'Amber' },
  green: { bg: '#2e7d32', fg: '#ffffff', label: 'Green' },
  teal: { bg: '#00796b', fg: '#ffffff', label: 'Teal' },
  sky: { bg: '#a9cdf5', fg: '#00005c', label: 'Light blue' },
  navy: { bg: '#0816a1', fg: '#ffffff', label: 'Dark blue' },
  violet: { bg: '#6a1b9a', fg: '#ffffff', label: 'Violet' },
  pink: { bg: '#ad1457', fg: '#ffffff', label: 'Pink' },
  slate: { bg: '#546e7a', fg: '#ffffff', label: 'Grey-blue' },
  grey: { bg: '#dfe3e8', fg: '#363b5c', label: 'Light grey' },
} as const

export type PaletteKey = keyof typeof PALETTE

export function swatch(key: string | null | undefined): { bg: string; fg: string } {
  return PALETTE[(key ?? 'grey') as PaletteKey] ?? PALETTE.grey
}

function luminance(hex: string): number {
  const channels = [1, 3, 5].map((index) => parseInt(hex.slice(index, index + 2), 16) / 255)
  const [r, g, b] = channels.map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4)) as [number, number, number]
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

/** WCAG contrast ratio between two #rrggbb colours. */
export function contrastRatio(a: string, b: string): number {
  const [light, dark] = [luminance(a), luminance(b)].sort((x, y) => y - x) as [number, number]
  return (light + 0.05) / (dark + 0.05)
}
