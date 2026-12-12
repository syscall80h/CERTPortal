import { describe, expect, it } from 'vitest'
import { sourcesOf } from './incident'

describe('sourcesOf', () => {
  it('lists linked tickets and builds their URLs from the connection templates', () => {
    const links = { rtir: 'https://rt.example/RTIR/Display.html?id={id}' }
    expect(sourcesOf({ rtirTicketId: '2041', irisCaseId: '31' }, links)).toEqual([
      { label: 'RTIR', text: 'RTIR #2041', url: 'https://rt.example/RTIR/Display.html?id=2041' },
      { label: 'DFIR-IRIS', text: 'DFIR-IRIS #31', url: undefined },
    ])
  })

  it('encodes the id and skips missing links', () => {
    expect(sourcesOf({ rtirTicketId: null, irisCaseId: 'a&b' }, { iris: 'https://iris/case?cid={id}' })).toEqual([
      { label: 'DFIR-IRIS', text: 'DFIR-IRIS #a&b', url: 'https://iris/case?cid=a%26b' },
    ])
  })
})
