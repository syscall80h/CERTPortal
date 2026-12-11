export type IncidentStatus = 'new' | 'ongoing' | 'pending' | 'cleaning' | 'billing'

export type Priority = 'P1' | 'P2' | 'P3'

export type CaseSource = 'TheHive' | 'RTIR'

export interface Incident {
  id: string
  codename: string
  client: string
  type: string
  status: IncidentStatus
  priority: Priority
  /** ISO timestamp of the last activity on the case. */
  lastActivityAt: string
  /** ISO date the case was opened. */
  openedOn: string
  daysOpen: number
  hoursUsed: number
  hoursBudget: number
  lead: string
  /** Index into PROCESS_STEPS of the step in progress. */
  stepIndex: number
  /** Index into ANALYSIS_TASKS of the analysis sub-task in progress. */
  analysisTaskIndex: number
  sources: CaseSource[]
  drpsTags: string[]
  contract: string
  projectManager: string
  billing: string
}

export interface ClosedIncident {
  id: string
  codename: string
  hoursSpent: number
  type: string
  lead: string
  report: string
}

export type TeamLoadTone = 'neutral' | 'on-call'

export type TeamAccent = 'blue' | 'purple' | 'amber' | 'neutral' | 'teal'

export interface TeamMember {
  name: string
  role: string
  load: string
  loadTone: TeamLoadTone
  accent: TeamAccent
}

export interface CaseAnalyst {
  name: string
  role: string
  hours: number
}

export interface WeeklyLoad {
  week: string
  /** Hours consumed as a share of contracted hours, 0 to 1. */
  ratio: number
}

export type DocumentState = 'validated' | 'shared' | 'generated' | 'in-review' | 'delivered' | 'invoiced'

export interface CaseDocument {
  id: string
  caseId: string
  name: string
  kind: 'PDF' | 'CSV'
  size: string
  author: string
  state: DocumentState
}

export type ActivityTone = 'danger' | 'success' | 'warn' | 'info'

export interface ActivityEntry {
  time: string
  title: string
  body: string
  tone: ActivityTone
}

export interface CollectorStatus {
  name: string
  online: boolean
  /** ISO timestamp the collector was last seen online. */
  lastSeenAt: string
}

export interface TeamRecords {
  week: number
  streakDays: number
  recordDays: number
  recordPeriod: string
  ongoingDelta: number
}

export interface CaseTimeline {
  /** Cumulative hours, one point per sample. */
  hours: number[]
  /** Contract forecast, same sampling. */
  forecast: number[]
  markers: { index: number; label: string; tone: 'warn' | 'pending' }[]
}

export interface PortalSnapshot {
  incidents: Incident[]
  closedIncidents: ClosedIncident[]
  team: TeamMember[]
  weeklyLoad: WeeklyLoad[]
  documents: CaseDocument[]
  collector: CollectorStatus
  records: TeamRecords
}

export interface CaseDetails {
  analysts: CaseAnalyst[]
  activity: ActivityEntry[]
  timeline: CaseTimeline
}

/** Field shown read-only in an action drawer. */
export interface ActionField {
  label: string
  value: string
  hint: string
}

export type ActionTone = 'default' | 'warn' | 'danger'

export interface ActionDrawerConfig {
  title: string
  body: string
  fields: ActionField[]
  hasNote?: boolean
  submitLabel: string
  loadingLabel: string
  doneTitle: string
  doneBody: string
  toast: string
  /** Performs the action once the user confirms. */
  run: () => Promise<unknown>
}
