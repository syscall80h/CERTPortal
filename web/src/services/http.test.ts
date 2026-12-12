import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, http, setCsrfToken, setUnauthorizedHandler } from './http'

function reply(status: number, body: unknown) {
  return vi.fn().mockResolvedValue(new Response(body === null ? null : JSON.stringify(body), { status }))
}

describe('http client', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    setCsrfToken(null)
    setUnauthorizedHandler(null)
  })

  it('sends the CSRF token on writes only', async () => {
    const fetchMock = reply(200, { ok: true })
    vi.stubGlobal('fetch', fetchMock)
    setCsrfToken('token-1')

    await http.get('/cases')
    await http.patch('/cases/1', { status: 'ongoing' })

    expect(fetchMock.mock.calls[0]![1].headers['X-CSRF-Token']).toBeUndefined()
    expect(fetchMock.mock.calls[1]![1].headers['X-CSRF-Token']).toBe('token-1')
    expect(fetchMock.mock.calls[1]![0]).toBe('/api/cases/1')
  })

  it('surfaces the API detail message', async () => {
    vi.stubGlobal('fetch', reply(409, { detail: 'This codename is already used' }))
    await expect(http.post('/cases', {})).rejects.toEqual(new ApiError(409, 'This codename is already used'))
  })

  it('names the field of a validation error', async () => {
    vi.stubGlobal('fetch', reply(422, { detail: [{ loc: ['body', 'hoursBudget'], msg: 'must be positive' }] }))
    await expect(http.post('/cases', {})).rejects.toThrow('hoursBudget: must be positive')
  })

  it('signals an expired session, except on auth calls', async () => {
    const handler = vi.fn()
    setUnauthorizedHandler(handler)
    vi.stubGlobal('fetch', reply(401, { detail: 'Not signed in' }))

    await expect(http.get('/auth/me')).rejects.toThrow()
    expect(handler).not.toHaveBeenCalled()
    await expect(http.get('/cases')).rejects.toThrow()
    expect(handler).toHaveBeenCalledOnce()
  })

  it('reports an unreachable server', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))
    await expect(http.get('/cases')).rejects.toEqual(new ApiError(0, 'The server cannot be reached'))
  })
})
