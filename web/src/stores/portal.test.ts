import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import type { CaseDetail, Incident, Overview } from '@/types/portal'
import { usePortalStore } from './portal'

const api = vi.hoisted(() => ({
  casesApi: { list: vi.fn(), update: vi.fn(), create: vi.fn(), setTeam: vi.fn(), setContacts: vi.fn() },
  overviewApi: { get: vi.fn() },
  membersApi: { list: vi.fn() },
  clientsApi: { list: vi.fn() },
  integrationsApi: { status: vi.fn(), incidentTypes: vi.fn() },
}))
vi.mock('@/services/api', () => api)

function incident(id: number, overrides: Partial<Incident> = {}): Incident {
  return {
    id,
    reference: `INC-${String(id).padStart(4, '0')}`,
    codename: `CASE ${id}`,
    client: { id: 1, name: 'Groupe Verdier' },
    incidentType: 'Ransomware',
    priority: 'P2',
    status: 'ongoing',
    stepIndex: 0,
    analysisTaskIndex: 0,
    openedOn: '2026-12-01',
    closedAt: null,
    lastActivityAt: `2026-12-0${id}T10:00:00Z`,
    daysOpen: 3,
    hoursBudget: 100,
    hoursRaw: 10,
    hoursWeighted: 12,
    lead: { id: 9, name: 'M. Ferrand' },
    projectManager: null,
    contractLabel: '',
    billingLabel: '',
    drpsTags: [],
    rtirTicketId: null,
    irisCaseId: null,
    ...overrides,
  }
}

const OVERVIEW: Overview = {
  kpis: { activeCases: 2, p1Cases: 1, weightedHoursThisWeek: 4, availableToday: 1, teamSize: 3 },
  weeklyHours: [],
  closedCases: [],
  rotation: [],
}

function detailOf(summary: Incident): CaseDetail {
  return { ...summary, team: [], contacts: [], activity: [], dailyHours: [] }
}

async function loadedStore() {
  const store = usePortalStore()
  await store.load()
  return store
}

describe('portal store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.resetAllMocks()
    api.casesApi.list.mockResolvedValue([
      incident(1, { priority: 'P1' }),
      incident(3, { client: { id: 2, name: 'Axelia Santé' }, lead: null }),
      incident(2, { status: 'billing', hoursWeighted: 80 }),
    ])
    api.overviewApi.get.mockResolvedValue(OVERVIEW)
    api.membersApi.list.mockResolvedValue([])
    api.clientsApi.list.mockResolvedValue([])
    api.integrationsApi.status.mockResolvedValue({
      collectors: [
        { id: 1, name: 'Velociraptor', reachable: true, version: '0.76.7', clientsOnline: 3, clientsTotal: 4, lastSeenAt: null, checkedAt: null, error: '' },
        { id: 2, name: 'Lab', reachable: false, version: '', clientsOnline: null, clientsTotal: null, lastSeenAt: null, checkedAt: null, error: 'down' },
        { id: 3, name: 'New', reachable: null, version: '', clientsOnline: null, clientsTotal: null, lastSeenAt: null, checkedAt: null, error: '' },
      ],
      ticketLinks: {},
    })
    api.integrationsApi.incidentTypes.mockResolvedValue(['Phishing', 'Ransomware'])
  })

  it('merges RTIR classifications with the types already in use', async () => {
    api.casesApi.list.mockResolvedValue([incident(1, { incidentType: 'Data leak' }), incident(2)])
    const store = await loadedStore()
    expect(store.incidentTypes).toEqual(['Data leak', 'Phishing', 'Ransomware'])
  })

  it('lists only collectors the last synchronisation could not reach', async () => {
    const store = await loadedStore()
    expect(store.unreachableCollectors.map((collector) => collector.name)).toEqual(['Lab'])
  })

  it('loads cases, figures, members and clients', async () => {
    const store = await loadedStore()
    expect(store.loadState).toBe('ready')
    expect(store.incidents).toHaveLength(3)
    expect(store.overview?.kpis.teamSize).toBe(3)
  })

  it('reports a failed load as an error, not as empty data', async () => {
    api.casesApi.list.mockRejectedValue(new Error('API down'))
    const store = await loadedStore()
    expect(store.loadState).toBe('error')
    expect(store.loadError).toBe('API down')
  })

  it('counts every incident except billing as active', async () => {
    const store = await loadedStore()
    expect(store.activeIncidents.map((item) => item.id)).toEqual([1, 3])
  })

  it('totals weighted hours and budgets over active incidents only', async () => {
    const store = await loadedStore()
    expect(store.hoursTotals).toEqual({ used: 24, budget: 200 })
  })

  it('sorts by latest activity and filters by status and search', async () => {
    const store = await loadedStore()
    expect(store.filteredIncidents.map((item) => item.id)).toEqual([3, 2, 1])

    store.statusFilter = 'billing'
    expect(store.filteredIncidents.map((item) => item.id)).toEqual([2])

    store.resetFilters()
    store.query = 'axelia'
    expect(store.filteredIncidents.map((item) => item.id)).toEqual([3])
    store.query = 'inc-0001'
    expect(store.filteredIncidents.map((item) => item.id)).toEqual([1])
    store.query = 'ferrand'
    expect(store.filteredIncidents.map((item) => item.id)).toEqual([2, 1])
  })

  it('counts incidents per status', async () => {
    const store = await loadedStore()
    expect(store.statusCounts.all).toBe(3)
    expect(store.statusCounts.ongoing).toBe(2)
    expect(store.statusCounts.billing).toBe(1)
  })

  it('advances to the next step and keeps the list in step with the API answer', async () => {
    const store = await loadedStore()
    api.casesApi.update.mockImplementation(async (id: number, patch: Partial<Incident>) =>
      detailOf({ ...store.findIncident(id)!, ...patch, lastActivityAt: '2026-12-12T09:00:00Z' }),
    )

    await store.advanceIncident(1)

    expect(api.casesApi.update).toHaveBeenCalledWith(1, { stepIndex: 1 })
    expect(store.findIncident(1)?.stepIndex).toBe(1)
    expect(store.filteredIncidents[0]?.id).toBe(1)
    expect(store.findIncident(1)).not.toHaveProperty('team')
  })

  it('adds a created case to the list', async () => {
    const store = await loadedStore()
    api.casesApi.create.mockResolvedValue(detailOf(incident(4)))
    await store.createIncident({
      clientId: 1,
      incidentType: 'BEC',
      priority: 'P2',
      contractLabel: '',
      hoursBudget: 0,
      billingLabel: '',
      drpsTags: [],
      rtirTicketId: null,
      irisCaseId: null,
    })
    expect(store.incidents.map((item) => item.id)).toContain(4)
  })

  it('forgets everything on sign-out', async () => {
    const store = await loadedStore()
    store.query = 'x'
    store.clear()
    expect(store.incidents).toEqual([])
    expect(store.loadState).toBe('idle')
    expect(store.query).toBe('')
  })
})
