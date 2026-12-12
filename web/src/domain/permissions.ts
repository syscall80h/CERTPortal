import type { CaseDetail, SessionUser } from '@/types/portal'

const RANK = { viewer: 0, analyst: 1, lead: 2, admin: 3 } as const

/** Mirrors the API rule: leads edit any case, analysts only the cases they work on. */
export function canEditCase(user: SessionUser | null, detail: Pick<CaseDetail, 'team'> | null): boolean {
  if (!user) return false
  if (RANK[user.role] >= RANK.lead) return true
  return user.role === 'analyst' && (detail?.team.some((member) => member.userId === user.id) ?? false)
}
