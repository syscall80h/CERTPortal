/** Shapes returned by the CERTPortal API (camelCase JSON). */

export type Role = 'admin' | 'lead' | 'analyst' | 'viewer'

export type IncidentStatus = 'new' | 'ongoing' | 'pending' | 'cleaning' | 'billing'

export type Priority = 'P1' | 'P2' | 'P3'

export type AvatarColor = 'blue' | 'purple' | 'amber' | 'teal' | 'neutral' | 'green' | 'red'

export interface SessionUser {
  id: number
  username: string
  displayName: string
  email: string | null
  role: Role
  isBreakGlass: boolean
  lastLoginAt: string | null
}

export interface SessionInfo {
  user: SessionUser
  csrfToken: string
}

export interface Ref {
  id: number
  name: string
}

export interface Incident {
  id: number
  /** INC-0001 */
  reference: string
  codename: string
  client: Ref
  incidentType: string
  priority: Priority
  status: IncidentStatus
  /** Index into PROCESS_STEPS of the step in progress. */
  stepIndex: number
  /** Index into ANALYSIS_TASKS of the analysis sub-task in progress. */
  analysisTaskIndex: number
  /** ISO date. */
  openedOn: string
  closedAt: string | null
  lastActivityAt: string
  daysOpen: number
  hoursBudget: number
  hoursRaw: number
  /** Weighted hours: what the budget consumes. */
  hoursWeighted: number
  lead: Ref | null
  projectManager: string | null
  contractLabel: string
  billingLabel: string
  drpsTags: string[]
  rtirTicketId: string | null
  irisCaseId: string | null
}

export interface CaseTeamMember {
  userId: number
  displayName: string
  avatarColor: AvatarColor
  isLead: boolean
  caseRole: string
  hoursRaw: number
  hoursWeighted: number
}

export interface CaseContact {
  id: number
  name: string
  title: string | null
  email: string | null
  phone: string | null
  isPm: boolean
}

export type ActivityTone = 'danger' | 'success' | 'warn' | 'info'

export interface ActivityEntry {
  id: number
  at: string
  actorLabel: string
  tone: ActivityTone
  title: string
  body: string
}

export interface CaseDetail extends Incident {
  team: CaseTeamMember[]
  contacts: CaseContact[]
  activity: ActivityEntry[]
  dailyHours: { day: string; hoursWeighted: number }[]
}

export interface CaseInput {
  clientId: number
  incidentType: string
  priority: Priority
  codename?: string | null
  contractLabel: string
  hoursBudget: number
  billingLabel: string
  drpsTags: string[]
  rtirTicketId: string | null
  irisCaseId: string | null
}

export type CasePatch = Partial<CaseInput & Pick<Incident, 'status' | 'stepIndex' | 'analysisTaskIndex'>>

export interface TeamInput {
  leadId: number | null
  leadRole?: string
  analysts: { userId: number; caseRole: string }[]
}

export interface Member {
  id: number
  username: string
  displayName: string
  email: string | null
  jobTitle: string | null
  avatarColor: AvatarColor
  role: Role
  isActive: boolean
  planningOrder: number
  lastLoginAt: string | null
}

export interface MemberInput {
  username?: string
  displayName: string
  email: string | null
  jobTitle: string | null
  avatarColor: AvatarColor
  isActive?: boolean
}

export interface Contact {
  id: number
  clientId: number
  name: string
  title: string | null
  email: string | null
  phone: string | null
}

export interface Client {
  id: number
  name: string
  contacts: Contact[]
}

export interface TimeRange {
  /** ISO date */
  day: string
  /** HH:MM */
  start: string
  end: string
}

export interface TimeEntryInput extends TimeRange {
  caseId: number
  userId?: number
  comment: string
}

export interface TimeEntry {
  id: number
  caseId: number
  caseReference: string
  caseCodename: string
  userId: number
  userName: string
  day: string
  start: string
  end: string
  startedAt: string
  endedAt: string
  rawMinutes: number
  hoursWeighted: number
  comment: string
}

export interface WeightPreview {
  startedAt: string
  endedAt: string
  rawMinutes: number
  hoursWeighted: number
  /** Minutes per coefficient, e.g. { "1": 120, "1.5": 60 } */
  breakdown: Record<string, number>
}

export interface RotationSlot {
  key: string
  label: string
  members: string[]
}

export interface Overview {
  kpis: {
    activeCases: number
    p1Cases: number
    weightedHoursThisWeek: number
    availableToday: number
    teamSize: number
  }
  weeklyHours: { weekStart: string; hoursWeighted: number }[]
  closedCases: Incident[]
  rotation: RotationSlot[]
}

export interface TaskType {
  id: number
  key: string | null
  name: string
  shortLabel: string
  color: string
  tentativeColor: string | null
  isActive: boolean
  sortOrder: number
}

export type TaskTypeInput = Omit<TaskType, 'id' | 'key'>

export interface PlanningCell {
  userId: number
  day: string
}

export interface PlanningTask extends PlanningCell {
  taskTypeId: number
  confirmed: boolean
  note: string
}

export interface Planning {
  year: number
  holidays: { day: string; name: string }[]
  members: { id: number; displayName: string; avatarColor: AvatarColor; planningOrder: number }[]
  tasks: PlanningTask[]
}

export type ConnectionKind = 'rtir' | 'iris' | 'velociraptor'

export interface ConnectionSettings {
  queue: string
  classificationField: string
  verifyTls: boolean
  caCert: string
}

export interface Connection {
  id: number
  kind: ConnectionKind
  name: string
  /** For Velociraptor, the gRPC address read from the API client file. */
  baseUrl: string | null
  settings: ConnectionSettings
  enabled: boolean
  /** The credential itself is never sent back. */
  hasSecret: boolean
  lastTestAt: string | null
  lastTestOk: boolean | null
  lastTestMessage: string
  lastSyncAt: string | null
  lastSyncOk: boolean | null
  lastSyncMessage: string
}

export interface ConnectionInput {
  name: string
  baseUrl: string | null
  settings: ConnectionSettings
  enabled: boolean
  /** Empty keeps the saved credential. */
  secret: string | null
}

export interface CollectorStatus {
  id: number
  name: string
  /** null until the first synchronisation. */
  reachable: boolean | null
  version: string
  clientsOnline: number | null
  clientsTotal: number | null
  lastSeenAt: string | null
  checkedAt: string | null
  error: string
}

export interface IntegrationStatus {
  collectors: CollectorStatus[]
  /** URL templates with an `{id}` placeholder. */
  ticketLinks: Partial<Record<'rtir' | 'iris', string>>
}

export interface ExternalTicket {
  id: number
  connectionId: number
  connectionName: string
  kind: 'rtir' | 'iris'
  externalId: string
  title: string
  status: string
  owner: string
  client: string
  classification: string
  openedAt: string | null
  url: string
  linkedCaseId: number | null
}

export interface AuditEvent {
  id: number
  at: string
  actorLabel: string
  event: string
  detail: Record<string, unknown>
  ip: string | null
}

/** Values for a new case imported from RTIR or DFIR-IRIS. */
export interface CasePrefill {
  clientName?: string
  incidentType?: string
  rtirTicketId?: string
  irisCaseId?: string
}
