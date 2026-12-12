import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { ApiError } from '@/services/http'
import { useSessionStore } from './session'

const api = vi.hoisted(() => ({
  authApi: { me: vi.fn(), login: vi.fn(), breakGlass: vi.fn(), logout: vi.fn() },
}))
vi.mock('@/services/api', () => api)

const ANALYST = {
  user: { id: 1, username: 'alice', displayName: 'Alice', email: null, role: 'analyst', isBreakGlass: false, lastLoginAt: null },
  csrfToken: 'csrf',
}

describe('session store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.resetAllMocks()
  })

  it('treats a 401 on restore as signed out', async () => {
    api.authApi.me.mockRejectedValue(new ApiError(401, 'Not signed in'))
    const session = useSessionStore()
    await session.restore()
    expect(session.state).toBe('signed-out')
  })

  it('lets other restore failures through, so the app can show them', async () => {
    api.authApi.me.mockRejectedValue(new ApiError(0, 'The server cannot be reached'))
    await expect(useSessionStore().restore()).rejects.toThrow('cannot be reached')
  })

  it('ranks roles', async () => {
    api.authApi.login.mockResolvedValue(ANALYST)
    const session = useSessionStore()
    await session.login('alice', 'pw')
    expect(session.can('viewer')).toBe(true)
    expect(session.can('analyst')).toBe(true)
    expect(session.can('lead')).toBe(false)
  })

  it('signs out locally even if the API call fails', async () => {
    api.authApi.login.mockResolvedValue(ANALYST)
    api.authApi.logout.mockRejectedValue(new ApiError(0, 'down'))
    const session = useSessionStore()
    await session.login('alice', 'pw')
    await expect(session.logout()).rejects.toThrow()
    expect(session.state).toBe('signed-out')
    expect(session.user).toBeNull()
  })
})
