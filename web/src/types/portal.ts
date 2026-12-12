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
