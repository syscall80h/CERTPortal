import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import type {
  CaseDetail,
  CaseInput,
  CasePatch,
  Client,
  Incident,
  IncidentStatus,
  IntegrationStatus,
  Member,
  Overview,
  TeamInput,
} from '@/types/portal'
import { casesApi, clientsApi, integrationsApi, membersApi, overviewApi } from '@/services/api'
import { errorMessage } from '@/services/http'
import { INCIDENT_STATUSES, isActive, matchesQuery, nextStepIndex, type StatusFilter } from '@/domain/incident'

export type LoadState = 'idle' | 'loading' | 'ready' | 'error'

function summaryOf(detail: CaseDetail): Incident {
  const { team: _team, contacts: _contacts, activity: _activity, dailyHours: _daily, ...summary } = detail
  return summary
}

export const usePortalStore = defineStore('portal', () => {
  const loadState = ref<LoadState>('idle')
  const loadError = ref<string | null>(null)

  const incidents = ref<Incident[]>([])
  const overview = ref<Overview | null>(null)
  const members = ref<Member[]>([])
  const clients = ref<Client[]>([])
  const integrations = ref<IntegrationStatus>({ collectors: [], ticketLinks: {} })
  /** Classifications read from RTIR. */
  const knownIncidentTypes = ref<string[]>([])

  const statusFilter = ref<StatusFilter>('all')
  const query = ref('')

  async function load(): Promise<void> {
    loadState.value = 'loading'
    loadError.value = null
    try {
      const [cases, figures, team, clientList, status, types] = await Promise.all([
        casesApi.list(),
        overviewApi.get(),
        membersApi.list(),
        clientsApi.list(),
        integrationsApi.status(),
        integrationsApi.incidentTypes(),
      ])
      integrations.value = status
      knownIncidentTypes.value = types
      incidents.value = cases
      overview.value = figures
      members.value = team
      clients.value = clientList
      loadState.value = 'ready'
    } catch (error) {
      loadError.value = errorMessage(error)
      loadState.value = 'error'
    }
  }

  async function refreshOverview(): Promise<void> {
    overview.value = await overviewApi.get()
  }

  async function refreshIntegrations(): Promise<void> {
    integrations.value = await integrationsApi.status()
  }

  async function refreshMembers(): Promise<void> {
    members.value = await membersApi.list()
  }

  async function refreshClients(): Promise<void> {
    clients.value = await clientsApi.list()
  }

  const activeIncidents = computed(() => incidents.value.filter(isActive))
  const activeMembers = computed(() => members.value.filter((member) => member.isActive))

  /** Incidents matching the status filter and search, latest activity first. */
  const filteredIncidents = computed(() =>
    incidents.value
      .filter(
        (incident) =>
          (statusFilter.value === 'all' || incident.status === statusFilter.value) &&
          matchesQuery(incident, query.value),
      )
      .sort((a, b) => b.lastActivityAt.localeCompare(a.lastActivityAt)),
  )

  const statusCounts = computed(() => {
    const counts = { all: incidents.value.length } as Record<StatusFilter, number>
    for (const status of INCIDENT_STATUSES) {
      counts[status] = incidents.value.filter((incident) => incident.status === status).length
    }
    return counts
  })

  /** Weighted hours against budgets, across active cases. */
  const hoursTotals = computed(() => ({
    used: activeIncidents.value.reduce((sum, incident) => sum + incident.hoursWeighted, 0),
    budget: activeIncidents.value.reduce((sum, incident) => sum + incident.hoursBudget, 0),
  }))

  const incidentTypes = computed(() =>
    [...new Set([...knownIncidentTypes.value, ...incidents.value.map((incident) => incident.incidentType)])].sort(),
  )

  /** Velociraptor servers that the last synchronisation could not reach. */
  const unreachableCollectors = computed(() =>
    integrations.value.collectors.filter((collector) => collector.reachable === false),
  )

  function findIncident(id: number): Incident | undefined {
    return incidents.value.find((incident) => incident.id === id)
  }

  /** Keeps the list in step with a case the API just returned. */
  function remember(detail: CaseDetail): CaseDetail {
    const summary = summaryOf(detail)
    const exists = incidents.value.some((incident) => incident.id === detail.id)
    incidents.value = exists
      ? incidents.value.map((incident) => (incident.id === detail.id ? summary : incident))
      : [summary, ...incidents.value]
    void refreshOverview().catch(() => undefined)
    return detail
  }

  async function createIncident(body: CaseInput): Promise<CaseDetail> {
    return remember(await casesApi.create(body))
  }

  async function updateIncident(id: number, patch: CasePatch): Promise<CaseDetail> {
    return remember(await casesApi.update(id, patch))
  }

  async function setTeam(id: number, body: TeamInput): Promise<CaseDetail> {
    return remember(await casesApi.setTeam(id, body))
  }

  async function setContacts(id: number, links: { contactId: number; isPm: boolean }[]): Promise<CaseDetail> {
    return remember(await casesApi.setContacts(id, links))
  }

  function advanceIncident(id: number): Promise<CaseDetail> {
    const incident = findIncident(id)
    if (!incident) return Promise.reject(new Error(`Unknown incident ${id}`))
    return updateIncident(id, { stepIndex: nextStepIndex(incident) })
  }

  function setIncidentStatus(id: number, status: IncidentStatus): Promise<CaseDetail> {
    return updateIncident(id, { status })
  }

  /** Forget everything on sign-out so the next user starts clean. */
  function clear(): void {
    incidents.value = []
    overview.value = null
    members.value = []
    clients.value = []
    integrations.value = { collectors: [], ticketLinks: {} }
    knownIncidentTypes.value = []
    loadState.value = 'idle'
    loadError.value = null
    resetFilters()
  }

  function resetFilters(): void {
    statusFilter.value = 'all'
    query.value = ''
  }

  return {
    loadState,
    loadError,
    incidents,
    overview,
    members,
    clients,
    integrations,
    statusFilter,
    query,
    activeIncidents,
    activeMembers,
    filteredIncidents,
    statusCounts,
    hoursTotals,
    incidentTypes,
    unreachableCollectors,
    load,
    refreshIntegrations,
    refreshOverview,
    refreshMembers,
    refreshClients,
    findIncident,
    remember,
    createIncident,
    updateIncident,
    setTeam,
    setContacts,
    advanceIncident,
    setIncidentStatus,
    resetFilters,
    clear,
  }
})
