import type { Incident, IncidentStatus } from '@/types/portal'

export const INCIDENT_STATUSES: IncidentStatus[] = ['new', 'ongoing', 'pending', 'cleaning', 'billing']

export const STATUS_LABELS: Record<IncidentStatus, string> = {
  new: 'New',
  ongoing: 'Ongoing',
  pending: 'Pending',
  cleaning: 'Cleaning',
  billing: 'Billing',
}

export const PROCESS_STEPS = ['Acquisition', 'Analysis', 'Report', 'Review', 'Cleaning', 'Validation'] as const

export const ANALYSIS_TASKS = ['Prefetch', 'MFT / USN', 'Registry hives', 'EVTX'] as const

/** Index of the process step that holds the analysis sub-tasks. */
export const ANALYSIS_STEP_INDEX = 1

export type StatusFilter = IncidentStatus | 'all'

/** Billing is the only status that no longer counts as active work. */
export function isActive(incident: Incident): boolean {
  return incident.status !== 'billing'
}

/** Share of the budget consumed by weighted hours; 0 when no budget is set. */
export function hoursPercent(incident: Pick<Incident, 'hoursWeighted' | 'hoursBudget'>): number {
  return budgetPercent(incident.hoursWeighted, incident.hoursBudget)
}

export function budgetPercent(used: number, budget: number): number {
  return budget > 0 ? Math.round((used / budget) * 100) : 0
}

export type HoursTone = 'ok' | 'warn' | 'over'

export function hoursTone(percent: number): HoursTone {
  if (percent >= 90) return 'over'
  if (percent >= 65) return 'warn'
  return 'ok'
}

export function nextStepIndex(incident: Incident): number {
  return Math.min(incident.stepIndex + 1, PROCESS_STEPS.length - 1)
}

export function nextStepLabel(incident: Incident): string {
  return PROCESS_STEPS[nextStepIndex(incident)]
}

export function matchesQuery(incident: Incident, query: string): boolean {
  const needle = query.trim().toLowerCase()
  if (!needle) return true
  const haystack = [incident.codename, incident.reference, incident.client.name, incident.incidentType, incident.lead?.name ?? '']
    .join(' ')
    .toLowerCase()
  return haystack.includes(needle)
}

export function initials(name: string): string {
  return name
    .replace(/\./g, ' ')
    .split(/\s+/)
    .filter(Boolean)
    .map((part) => part[0]!.toUpperCase())
    .join('')
    .slice(0, 2)
}

/** Tools the case is linked to. */
export function sourcesOf(incident: Pick<Incident, 'rtirTicketId' | 'irisCaseId'>): string[] {
  return [incident.rtirTicketId ? 'RTIR' : null, incident.irisCaseId ? 'DFIR-IRIS' : null].filter(
    (source): source is string => source !== null,
  )
}
