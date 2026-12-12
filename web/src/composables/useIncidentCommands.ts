import { usePortalStore } from '@/stores/portal'
import { useToast } from './useToast'
import { PROCESS_STEPS, STATUS_LABELS } from '@/domain/incident'
import { errorMessage } from '@/services/http'
import type { CaseDetail, IncidentStatus } from '@/types/portal'

/** Incident mutations triggered from the UI, with their confirmation or failure toast. */
export function useIncidentCommands() {
  const store = usePortalStore()
  const toast = useToast()

  async function advance(id: number): Promise<CaseDetail | undefined> {
    try {
      const updated = await store.advanceIncident(id)
      toast.show(`${updated.codename} → step “${PROCESS_STEPS[updated.stepIndex]}” started`)
      return updated
    } catch (error) {
      toast.show(`Could not advance the case: ${errorMessage(error)}`, 'error')
      return undefined
    }
  }

  async function setStatus(id: number, status: IncidentStatus): Promise<CaseDetail | undefined> {
    try {
      const updated = await store.setIncidentStatus(id, status)
      toast.show(`${updated.codename} status → ${STATUS_LABELS[status]}`)
      return updated
    } catch (error) {
      toast.show(`Could not change the status: ${errorMessage(error)}`, 'error')
      return undefined
    }
  }

  return { advance, setStatus }
}
