import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import type { Role, SessionInfo, SessionUser } from '@/types/portal'
import { authApi } from '@/services/api'
import { ApiError, setCsrfToken } from '@/services/http'

const ROLE_RANK: Record<Role, number> = { viewer: 0, analyst: 1, lead: 2, admin: 3 }

export const ROLE_LABELS: Record<Role, string> = {
  admin: 'Admin',
  lead: 'Lead',
  analyst: 'Analyst',
  viewer: 'Read-only',
}

export const useSessionStore = defineStore('session', () => {
  const user = ref<SessionUser | null>(null)
  /** 'unknown' until the first /auth/me answer. */
  const state = ref<'unknown' | 'signed-in' | 'signed-out'>('unknown')

  function apply(info: SessionInfo | null): void {
    user.value = info?.user ?? null
    setCsrfToken(info?.csrfToken ?? null)
    state.value = info ? 'signed-in' : 'signed-out'
  }

  async function restore(): Promise<void> {
    try {
      apply(await authApi.me())
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) apply(null)
      else throw error
    }
  }

  async function login(username: string, password: string): Promise<void> {
    apply(await authApi.login(username, password))
  }

  async function breakGlass(password: string): Promise<void> {
    apply(await authApi.breakGlass(password))
  }

  async function logout(): Promise<void> {
    try {
      await authApi.logout()
    } finally {
      apply(null)
    }
  }

  /** Session ended server-side (expiry, deactivation). */
  function expire(): void {
    apply(null)
  }

  function can(minimum: Role): boolean {
    return user.value !== null && ROLE_RANK[user.value.role] >= ROLE_RANK[minimum]
  }

  const isBreakGlass = computed(() => user.value?.isBreakGlass ?? false)

  return { user, state, isBreakGlass, restore, login, breakGlass, logout, expire, can }
})
