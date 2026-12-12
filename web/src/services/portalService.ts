import type { CaseDetails, Incident, PortalSnapshot } from '@/types/portal'
import {
  CLOSED_INCIDENTS,
  DEFAULT_ANALYSTS,
  DOCUMENTS,
  PALE_HORIZON_ACTIVITY,
  RECORDS,
  TEAM,
  WEEKLY_LOAD,
  buildCollector,
  buildIncidents,
  buildTimeline,
} from './mockData'
import { formatDate } from '@/domain/format'

/**
 * Data access for the portal. Backed by in-memory sample data for now;
 * replace the bodies with API calls (TheHive / RTIR sync backend) later.
 */
export interface PortalService {
  fetchSnapshot(): Promise<PortalSnapshot>
  fetchCaseDetails(incidentId: string): Promise<CaseDetails>
  updateIncident(incidentId: string, patch: Partial<Incident>): Promise<Incident>
  /** Runs a workflow action (report generation, SFTP provisioning, …), optionally on one case. */
  runAction(actionId: string, incidentId?: string): Promise<void>
}

const LATENCY_MS = 250
const ACTION_LATENCY_MS = 1100

function wait(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

export function createMockPortalService(options: { latencyMs?: number; actionLatencyMs?: number } = {}): PortalService {
  const latency = options.latencyMs ?? LATENCY_MS
  const actionLatency = options.actionLatencyMs ?? ACTION_LATENCY_MS
  const now = new Date()
  let incidents = buildIncidents(now)

  function findIncident(incidentId: string): Incident {
    const incident = incidents.find((item) => item.id === incidentId)
    if (!incident) throw new Error(`Unknown incident ${incidentId}`)
    return incident
  }

  return {
    async fetchSnapshot() {
      await wait(latency)
      return {
        incidents: incidents.map((incident) => ({ ...incident })),
        closedIncidents: CLOSED_INCIDENTS,
        team: TEAM,
        weeklyLoad: WEEKLY_LOAD,
        documents: DOCUMENTS,
        collector: buildCollector(now),
        records: RECORDS,
      }
    },

    async fetchCaseDetails(incidentId) {
      await wait(latency)
      const incident = findIncident(incidentId)
      const activity =
        incident.id === 'INC-2481'
          ? PALE_HORIZON_ACTIVITY
          : [
              {
                time: formatDate(incident.openedOn),
                title: 'Case opened',
                body: `Created in ${incident.sources.join(' and ')}, assigned to ${incident.lead}.`,
                tone: 'info' as const,
              },
            ]
      return { analysts: DEFAULT_ANALYSTS, activity, timeline: buildTimeline(incident) }
    },

    async updateIncident(incidentId, patch) {
      await wait(latency / 2)
      const updated = { ...findIncident(incidentId), ...patch, lastActivityAt: new Date().toISOString() }
      incidents = incidents.map((item) => (item.id === incidentId ? updated : item))
      return { ...updated }
    },

    async runAction(_actionId, incidentId) {
      if (incidentId) findIncident(incidentId)
      await wait(actionLatency)
    },
  }
}

let activeService: PortalService = createMockPortalService()

export function getPortalService(): PortalService {
  return activeService
}

/** Swap the data source, e.g. for tests or once the real API exists. */
export function setPortalService(service: PortalService): void {
  activeService = service
}
