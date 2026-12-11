import type {
  ActivityEntry,
  CaseAnalyst,
  CaseDocument,
  CaseTimeline,
  ClosedIncident,
  CollectorStatus,
  Incident,
  TeamMember,
  TeamRecords,
  WeeklyLoad,
} from '@/types/portal'

/** Sample data, timed relative to when the app loads so it always reads as live. */

function minutesAgo(minutes: number, now: Date): string {
  return new Date(now.getTime() - minutes * 60_000).toISOString()
}

function daysAgoAt(days: number, hours: number, minutes: number, now: Date): string {
  const date = new Date(now.getFullYear(), now.getMonth(), now.getDate() - days, hours, minutes)
  return date.toISOString()
}

export function buildIncidents(now: Date): Incident[] {
  return [
    {
      id: 'INC-2481',
      codename: 'PALE HORIZON',
      client: 'Groupe Verdier',
      type: 'Ransomware',
      status: 'ongoing',
      priority: 'P1',
      lastActivityAt: minutesAgo(12, now),
      openedOn: '2026-09-02',
      daysOpen: 9,
      hoursUsed: 284,
      hoursBudget: 684,
      lead: 'M. Ferrand',
      stepIndex: 1,
      analysisTaskIndex: 1,
      sources: ['TheHive', 'RTIR'],
      drpsTags: ['Leaks', 'Forensic', 'V.T.'],
      contract: 'Framework contract · 684h',
      projectManager: 'L. Baraut',
      billing: 'Monthly · Q3',
    },
    {
      id: 'INC-2479',
      codename: 'COLD MERIDIAN',
      client: 'Axelia Santé',
      type: 'Exfiltration',
      status: 'new',
      priority: 'P1',
      lastActivityAt: minutesAgo(41, now),
      openedOn: '2026-09-10',
      daysOpen: 2,
      hoursUsed: 18,
      hoursBudget: 160,
      lead: 'S. Nadeau',
      stepIndex: 0,
      analysisTaskIndex: 0,
      sources: ['TheHive'],
      drpsTags: ['Leaks', 'V.T.'],
      contract: 'One-off engagement · 160h',
      projectManager: 'L. Baraut',
      billing: 'At closure',
    },
    {
      id: 'INC-2470',
      codename: 'QUIET LANTERN',
      client: 'Norbail Industrie',
      type: 'BEC',
      status: 'pending',
      priority: 'P2',
      lastActivityAt: minutesAgo(180, now),
      openedOn: '2026-08-28',
      daysOpen: 14,
      hoursUsed: 96,
      hoursBudget: 120,
      lead: 'K. Oyelaran',
      stepIndex: 2,
      analysisTaskIndex: 0,
      sources: ['RTIR'],
      drpsTags: ['Forensic'],
      contract: 'Framework contract · 120h',
      projectManager: 'C. Weiss',
      billing: 'Monthly · Q3',
    },
    {
      id: 'INC-2464',
      codename: 'IRON FABLE',
      client: 'Cerval Mobility',
      type: 'Ransomware',
      status: 'cleaning',
      priority: 'P2',
      lastActivityAt: daysAgoAt(1, 18, 24, now),
      openedOn: '2026-08-12',
      daysOpen: 30,
      hoursUsed: 402,
      hoursBudget: 420,
      lead: 'M. Ferrand',
      stepIndex: 4,
      analysisTaskIndex: 0,
      sources: ['TheHive', 'RTIR'],
      drpsTags: ['Forensic', 'V.T.'],
      contract: 'Framework contract · 420h',
      projectManager: 'C. Weiss',
      billing: 'Monthly · Q3',
    },
    {
      id: 'INC-2458',
      codename: 'WHITE ORCHARD',
      client: 'Mutuelle Saint-Anne',
      type: 'Data leak',
      status: 'billing',
      priority: 'P3',
      lastActivityAt: daysAgoAt(2, 10, 15, now),
      openedOn: '2026-08-01',
      daysOpen: 41,
      hoursUsed: 210,
      hoursBudget: 210,
      lead: 'S. Nadeau',
      stepIndex: 5,
      analysisTaskIndex: 0,
      sources: ['RTIR'],
      drpsTags: ['Leaks'],
      contract: 'One-off engagement · 210h',
      projectManager: 'L. Baraut',
      billing: 'Invoiced on 09 Sep',
    },
    {
      id: 'INC-2452',
      codename: 'BRASS CANOPY',
      client: 'Vialta Logistique',
      type: 'Unauthorized access',
      status: 'ongoing',
      priority: 'P2',
      lastActivityAt: minutesAgo(300, now),
      openedOn: '2026-09-05',
      daysOpen: 6,
      hoursUsed: 61,
      hoursBudget: 240,
      lead: 'K. Oyelaran',
      stepIndex: 1,
      analysisTaskIndex: 0,
      sources: ['TheHive'],
      drpsTags: ['Forensic'],
      contract: 'Framework contract · 240h',
      projectManager: 'C. Weiss',
      billing: 'Monthly · Q3',
    },
  ]
}

export const CLOSED_INCIDENTS: ClosedIncident[] = [
  { id: 'INC-2441', codename: 'GREY TESSERA', hoursSpent: 412, type: 'Ransomware', lead: 'M. Ferrand', report: 'Final delivered' },
  { id: 'INC-2436', codename: 'SILENT FORGE', hoursSpent: 268, type: 'BEC', lead: 'S. Nadeau', report: 'Final delivered' },
  { id: 'INC-2430', codename: 'AMBER STRAND', hoursSpent: 196, type: 'Exfiltration', lead: 'K. Oyelaran', report: 'Final delivered' },
  { id: 'INC-2424', codename: 'NORTH BASALT', hoursSpent: 154, type: 'Data leak', lead: 'M. Ferrand', report: 'Final delivered' },
  { id: 'INC-2418', codename: 'DRY LATTICE', hoursSpent: 121, type: 'Unauthorized access', lead: 'T. Rouvier', report: 'Final delivered' },
  { id: 'INC-2411', codename: 'PLAIN VESSEL', hoursSpent: 98, type: 'BEC', lead: 'S. Nadeau', report: 'Final delivered' },
]

export const TEAM: TeamMember[] = [
  { name: 'M. Ferrand', role: 'Team lead', load: '2 cases', loadTone: 'neutral', accent: 'blue' },
  { name: 'C. Weiss', role: 'Coordinator (this week)', load: 'coord.', loadTone: 'neutral', accent: 'purple' },
  { name: 'S. Nadeau', role: 'On-call (this week)', load: 'on-call', loadTone: 'on-call', accent: 'amber' },
  { name: 'K. Oyelaran', role: 'Analyst (this week)', load: '2 cases', loadTone: 'neutral', accent: 'neutral' },
  { name: 'T. Rouvier', role: 'Triage (this week)', load: '14 alerts', loadTone: 'neutral', accent: 'teal' },
]

export const WEEKLY_LOAD: WeeklyLoad[] = [
  { week: 'W30', ratio: 0.42 },
  { week: 'W31', ratio: 0.58 },
  { week: 'W32', ratio: 0.51 },
  { week: 'W33', ratio: 0.74 },
  { week: 'W34', ratio: 0.66 },
  { week: 'W35', ratio: 0.88 },
  { week: 'W36', ratio: 0.79 },
  { week: 'W37', ratio: 0.96 },
]

export const RECORDS: TeamRecords = {
  week: 37,
  streakDays: 37,
  recordDays: 58,
  recordPeriod: 'March 2026',
  ongoingDelta: 2,
}

export const DOCUMENTS: CaseDocument[] = [
  { id: 'doc-1', caseId: 'INC-2481', name: 'Preliminary report — PALE HORIZON', kind: 'PDF', size: '1.4 MB', author: 'M. Ferrand', state: 'validated' },
  { id: 'doc-2', caseId: 'INC-2481', name: 'Remediation action plan v3', kind: 'PDF', size: '820 KB', author: 'L. Baraut', state: 'shared' },
  { id: 'doc-3', caseId: 'INC-2481', name: 'Consolidated timeline d1→d+9', kind: 'CSV', size: '6.1 MB', author: 'Automatic', state: 'generated' },
  { id: 'doc-4', caseId: 'INC-2481', name: 'Interim report v0.4', kind: 'PDF', size: '2.2 MB', author: 'S. Nadeau', state: 'in-review' },
  { id: 'doc-5', caseId: 'INC-2441', name: 'Final report — GREY TESSERA', kind: 'PDF', size: '3.8 MB', author: 'M. Ferrand', state: 'delivered' },
  { id: 'doc-6', caseId: 'INC-2464', name: 'WDN August 2026 — Cerval Mobility', kind: 'PDF', size: '410 KB', author: 'Finance control', state: 'invoiced' },
]

export function buildCollector(now: Date): CollectorStatus {
  return { name: 'Velociraptor collector', online: false, lastSeenAt: minutesAgo(14, now) }
}

export const DEFAULT_ANALYSTS: CaseAnalyst[] = [
  { name: 'S. Nadeau', role: 'Forensic analyst', hours: 96 },
  { name: 'K. Oyelaran', role: 'Malware analyst', hours: 74 },
  { name: 'T. Rouvier', role: 'Triage / acquisition', hours: 31 },
]

export const PALE_HORIZON_ACTIVITY: ActivityEntry[] = [
  { time: '14:06', title: 'Velociraptor collector offline', body: '2 MFT collections moved back to the queue.', tone: 'danger' },
  { time: '13:12', title: 'Analysis — Prefetch validated', body: 'S. Nadeau closed the sub-task and attached 14 artefacts.', tone: 'success' },
  { time: '11:40', title: 'Process follow-up', body: 'Follow-up sent to the client, acknowledged by the PM.', tone: 'warn' },
  { time: '09:05', title: 'Preliminary report shared', body: 'SFTP drop + automatic email to the client CISO.', tone: 'info' },
  { time: 'yesterday', title: 'Acquisition complete', body: '38 workstations and 4 servers acquired, 284h consumed.', tone: 'success' },
]

/** Cumulative-hours shape (0 to 1 of hours used) and contract forecast (0 to 1 of budget). */
const HOURS_SHAPE = [0.06, 0.12, 0.23, 0.21, 0.42, 0.48, 0.46, 0.65, 0.8, 0.87, 1]
const FORECAST_SHAPE = [0.02, 0.04, 0.08, 0.1, 0.17, 0.21, 0.25, 0.32, 0.4, 0.47, 0.55]

export function buildTimeline(incident: Incident): CaseTimeline {
  return {
    hours: HOURS_SHAPE.map((ratio) => Math.round(ratio * incident.hoursUsed)),
    forecast: FORECAST_SHAPE.map((ratio) => Math.round(ratio * incident.hoursBudget * 0.6)),
    markers: [
      { index: 4, label: 'Follow-up', tone: 'warn' },
      { index: 7, label: 'Prelim. report', tone: 'pending' },
    ],
  }
}
