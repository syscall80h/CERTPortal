import type { ConnectionKind } from '@/types/portal'

export const KIND_LABELS: Record<ConnectionKind, string> = {
  rtir: 'RTIR',
  iris: 'DFIR-IRIS',
  velociraptor: 'Velociraptor',
}
