import { beforeEach, describe, expect, it } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { usePortalStore } from './portal'
import { createMockPortalService, setPortalService, type PortalService } from '@/services/portalService'
import { PROCESS_STEPS } from '@/domain/incident'

async function loadedStore() {
  const store = usePortalStore()
  await store.load()
  return store
}

describe('portal store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    setPortalService(createMockPortalService({ latencyMs: 0, actionLatencyMs: 0 }))
  })

  it('loads the snapshot', async () => {
    const store = await loadedStore()
    expect(store.loadState).toBe('ready')
    expect(store.incidents).toHaveLength(6)
  })

  it('reports a failed load as an error, not as empty data', async () => {
    const failing = { ...createMockPortalService(), fetchSnapshot: () => Promise.reject(new Error('API down')) }
    setPortalService(failing as PortalService)
    const store = await loadedStore()
    expect(store.loadState).toBe('error')
    expect(store.loadError).toBe('API down')
  })

  it('counts every incident except billing as active', async () => {
    const store = await loadedStore()
    expect(store.activeIncidents.map((incident) => incident.id)).not.toContain('INC-2458')
    expect(store.activeIncidents).toHaveLength(5)
  })

  it('totals hours across all incidents', async () => {
    const store = await loadedStore()
    expect(store.hoursTotals).toEqual({ used: 1071, budget: 1834 })
  })

  it('filters by status and by query together', async () => {
    const store = await loadedStore()
    store.statusFilter = 'ongoing'
    expect(store.filteredIncidents.map((incident) => incident.id)).toEqual(['INC-2481', 'INC-2452'])

    store.query = 'vialta'
    expect(store.filteredIncidents.map((incident) => incident.id)).toEqual(['INC-2452'])

    store.resetFilters()
    expect(store.filteredIncidents).toHaveLength(6)
  })

  it('sorts filtered incidents by latest activity first', async () => {
    const store = await loadedStore()
    expect(store.filteredIncidents.map((incident) => incident.id)).toEqual([
      'INC-2481',
      'INC-2479',
      'INC-2470',
      'INC-2452',
      'INC-2464',
      'INC-2458',
    ])
  })

  it('matches the query against codename, id, client, type and lead', async () => {
    const store = await loadedStore()
    for (const needle of ['pale horizon', 'inc-2470', 'axelia', 'bec', 'oyelaran']) {
      store.query = needle
      expect(store.filteredIncidents.length, needle).toBeGreaterThan(0)
    }
    store.query = 'no such case'
    expect(store.filteredIncidents).toHaveLength(0)
  })

  it('counts incidents per status', async () => {
    const store = await loadedStore()
    expect(store.statusCounts).toEqual({ all: 6, new: 1, ongoing: 2, pending: 1, cleaning: 1, billing: 1 })
  })

  it('advances an incident one step and stops at the last step', async () => {
    const store = await loadedStore()
    await store.advanceIncident('INC-2481')
    expect(store.findIncident('INC-2481')?.stepIndex).toBe(2)

    await store.advanceIncident('INC-2458')
    expect(store.findIncident('INC-2458')?.stepIndex).toBe(PROCESS_STEPS.length - 1)
  })

  it('changes status and refreshes last activity', async () => {
    const store = await loadedStore()
    const before = store.findIncident('INC-2470')!.lastActivityAt
    await store.setIncidentStatus('INC-2470', 'ongoing')
    const after = store.findIncident('INC-2470')!
    expect(after.status).toBe('ongoing')
    expect(new Date(after.lastActivityAt).getTime()).toBeGreaterThan(new Date(before).getTime())
  })
})
