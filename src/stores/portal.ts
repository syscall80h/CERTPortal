import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import type {
  CaseDocument,
  ClosedIncident,
  CollectorStatus,
  Incident,
  IncidentStatus,
  TeamMember,
  TeamRecords,
  WeeklyLoad,
} from '@/types/portal'
import { getPortalService } from '@/services/portalService'
import { INCIDENT_STATUSES, isActive, matchesQuery, nextStepIndex, type StatusFilter } from '@/domain/incident'

export type LoadState = 'idle' | 'loading' | 'ready' | 'error'

export const usePortalStore = defineStore('portal', () => {
  const loadState = ref<LoadState>('idle')
  const loadError = ref<string | null>(null)

  const incidents = ref<Incident[]>([])
  const closedIncidents = ref<ClosedIncident[]>([])
  const team = ref<TeamMember[]>([])
  const weeklyLoad = ref<WeeklyLoad[]>([])
  const documents = ref<CaseDocument[]>([])
  const collector = ref<CollectorStatus | null>(null)
  const records = ref<TeamRecords | null>(null)

  const statusFilter = ref<StatusFilter>('all')
  const query = ref('')

  async function load(): Promise<void> {
    loadState.value = 'loading'
    loadError.value = null
    try {
      const snapshot = await getPortalService().fetchSnapshot()
      incidents.value = snapshot.incidents
      closedIncidents.value = snapshot.closedIncidents
      team.value = snapshot.team
      weeklyLoad.value = snapshot.weeklyLoad
      documents.value = snapshot.documents
      collector.value = snapshot.collector
      records.value = snapshot.records
      loadState.value = 'ready'
    } catch (error) {
      loadError.value = error instanceof Error ? error.message : String(error)
      loadState.value = 'error'
    }
  }

  const activeIncidents = computed(() => incidents.value.filter(isActive))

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

  const hoursTotals = computed(() => ({
    used: incidents.value.reduce((sum, incident) => sum + incident.hoursUsed, 0),
    budget: incidents.value.reduce((sum, incident) => sum + incident.hoursBudget, 0),
  }))

  function findIncident(id: string): Incident | undefined {
    return incidents.value.find((incident) => incident.id === id)
  }

  function documentsForCase(caseId: string): CaseDocument[] {
    return documents.value.filter((document) => document.caseId === caseId)
  }

  async function updateIncident(id: string, patch: Partial<Incident>): Promise<Incident> {
    const updated = await getPortalService().updateIncident(id, patch)
    incidents.value = incidents.value.map((incident) => (incident.id === id ? updated : incident))
    return updated
  }

  function advanceIncident(id: string): Promise<Incident> {
    const incident = findIncident(id)
    if (!incident) return Promise.reject(new Error(`Unknown incident ${id}`))
    return updateIncident(id, { stepIndex: nextStepIndex(incident) })
  }

  function setIncidentStatus(id: string, status: IncidentStatus): Promise<Incident> {
    return updateIncident(id, { status })
  }

  function resetFilters(): void {
    statusFilter.value = 'all'
    query.value = ''
  }

  return {
    loadState,
    loadError,
    incidents,
    closedIncidents,
    team,
    weeklyLoad,
    documents,
    collector,
    records,
    statusFilter,
    query,
    activeIncidents,
    filteredIncidents,
    statusCounts,
    hoursTotals,
    load,
    findIncident,
    documentsForCase,
    updateIncident,
    advanceIncident,
    setIncidentStatus,
    resetFilters,
  }
})
