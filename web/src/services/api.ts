import { http } from './http'
import type {
  AuditEvent,
  CaseDetail,
  CaseInput,
  CasePatch,
  Client,
  Connection,
  ConnectionInput,
  ConnectionKind,
  Contact,
  ExternalTicket,
  Incident,
  IntegrationStatus,
  Member,
  MemberInput,
  Overview,
  Planning,
  PlanningCell,
  PlanningTask,
  TaskType,
  TaskTypeInput,
  SessionInfo,
  TeamInput,
  TimeEntry,
  TimeEntryInput,
  TimeRange,
  WeightPreview,
} from '@/types/portal'

export function query(params: Record<string, string | number | undefined>): string {
  const entries = Object.entries(params).filter((entry): entry is [string, string | number] => entry[1] !== undefined)
  return entries.length ? `?${new URLSearchParams(entries.map(([key, value]) => [key, String(value)]))}` : ''
}

export const authApi = {
  me: () => http.get<SessionInfo>('/auth/me'),
  login: (username: string, password: string) => http.post<SessionInfo>('/auth/login', { username, password }),
  breakGlass: (password: string) => http.post<SessionInfo>('/auth/break-glass', { password }),
  logout: () => http.post<void>('/auth/logout'),
}

export const casesApi = {
  list: () => http.get<Incident[]>('/cases'),
  get: (id: number) => http.get<CaseDetail>(`/cases/${id}`),
  create: (body: CaseInput) => http.post<CaseDetail>('/cases', body),
  update: (id: number, patch: CasePatch) => http.patch<CaseDetail>(`/cases/${id}`, patch),
  setTeam: (id: number, body: TeamInput) => http.put<CaseDetail>(`/cases/${id}/team`, body),
  setContacts: (id: number, links: { contactId: number; isPm: boolean }[]) =>
    http.put<CaseDetail>(`/cases/${id}/contacts`, links),
}

export const overviewApi = {
  get: () => http.get<Overview>('/overview'),
}

export const membersApi = {
  list: () => http.get<Member[]>('/members'),
  create: (body: MemberInput & { username: string }) => http.post<Member>('/members', body),
  update: (id: number, body: Partial<MemberInput> & { planningOrder?: number }) =>
    http.patch<Member>(`/members/${id}`, body),
  order: (memberIds: number[]) => http.put<Member[]>('/members/order', { memberIds }),
}

export const clientsApi = {
  list: () => http.get<Client[]>('/clients'),
  create: (name: string) => http.post<Client>('/clients', { name }),
  rename: (id: number, name: string) => http.patch<Client>(`/clients/${id}`, { name }),
  createContact: (body: Omit<Contact, 'id'>) => http.post<Contact>('/contacts', body),
  updateContact: (id: number, body: Omit<Contact, 'id'>) => http.put<Contact>(`/contacts/${id}`, body),
  deleteContact: (id: number) => http.delete(`/contacts/${id}`),
}

export const timeApi = {
  list: (params: { userId?: number; caseId?: number; from?: string; to?: string }) =>
    http.get<TimeEntry[]>(`/time-entries${query(params)}`),
  preview: (range: TimeRange) => http.post<WeightPreview>('/time-entries/preview', range),
  create: (body: TimeEntryInput) => http.post<TimeEntry>('/time-entries', body),
  update: (id: number, body: TimeEntryInput) => http.put<TimeEntry>(`/time-entries/${id}`, body),
  remove: (id: number) => http.delete(`/time-entries/${id}`),
}

export const taskTypesApi = {
  list: () => http.get<TaskType[]>('/task-types'),
  create: (body: TaskTypeInput) => http.post<TaskType>('/task-types', body),
  update: (id: number, body: TaskTypeInput) => http.put<TaskType>(`/task-types/${id}`, body),
}

export const planningApi = {
  get: (year: number) => http.get<Planning>(`/planning${query({ year })}`),
  set: (body: { cells: PlanningCell[]; taskTypeId: number; confirmed: boolean; note: string }) =>
    http.put<PlanningTask[]>('/planning/cells', body),
  clear: (cells: PlanningCell[]) => http.post<void>('/planning/clear', { cells }),
  confirm: (cells: PlanningCell[], confirmed = true) => http.post<PlanningTask[]>('/planning/confirm', { cells, confirmed }),
}

export const integrationsApi = {
  list: () => http.get<Connection[]>('/integrations/connections'),
  create: (body: ConnectionInput & { kind: ConnectionKind }) => http.post<Connection>('/integrations/connections', body),
  update: (id: number, body: ConnectionInput) => http.put<Connection>(`/integrations/connections/${id}`, body),
  remove: (id: number) => http.delete(`/integrations/connections/${id}`),
  test: (id: number) => http.post<Connection>(`/integrations/connections/${id}/test`),
  sync: (id: number) => http.post<Connection>(`/integrations/connections/${id}/sync`),
  status: () => http.get<IntegrationStatus>('/integrations/status'),
  tickets: (kind?: 'rtir' | 'iris') => http.get<ExternalTicket[]>(`/integrations/tickets${query({ kind })}`),
  incidentTypes: () => http.get<string[]>('/incident-types'),
}

export const auditApi = {
  list: (params: { from?: string; to?: string; actor?: string; event?: string; limit?: number }) =>
    http.get<AuditEvent[]>(`/audit${query(params)}`),
  eventTypes: () => http.get<string[]>('/audit/event-types'),
}
