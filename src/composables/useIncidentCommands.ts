import { usePortalStore } from '@/stores/portal'
import { useToast } from './useToast'
import { PROCESS_STEPS, STATUS_LABELS } from '@/domain/incident'
import type { IncidentStatus } from '@/types/portal'

/** Incident mutations triggered from the UI, with their confirmation or failure toast. */
export function useIncidentCommands() {
  const store = usePortalStore()
  const toast = useToast()

  async function advance(id: string): Promise<void> {
    try {
      const updated = await store.advanceIncident(id)
      toast.show(`${updated.codename} → step “${PROCESS_STEPS[updated.stepIndex]}” started`)
    } catch {
      toast.show('Could not advance the case. Try again.', 'error')
    }
  }

  async function setStatus(id: string, status: IncidentStatus): Promise<void> {
    try {
      const updated = await store.setIncidentStatus(id, status)
      toast.show(`${updated.codename} status → ${STATUS_LABELS[status]}`)
    } catch {
      toast.show('Could not change the status. Try again.', 'error')
    }
  }

  return { advance, setStatus }
}
