import type { DocumentState } from '@/types/portal'
import type { SoftTagTone } from '@/components/ui/SoftTag.vue'

export const DOCUMENT_STATES: Record<DocumentState, { label: string; tone: SoftTagTone }> = {
  validated: { label: 'Validated', tone: 'success' },
  shared: { label: 'Shared', tone: 'info' },
  generated: { label: 'Generated', tone: 'neutral' },
  'in-review': { label: 'In review', tone: 'warn' },
  delivered: { label: 'Delivered', tone: 'success' },
  invoiced: { label: 'Invoiced', tone: 'neutral' },
}
