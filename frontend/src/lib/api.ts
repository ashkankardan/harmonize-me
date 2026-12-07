import type { Example, HarmonizeResponse, Knowledge, Note } from './types'

export class ApiError extends Error {}

const UNREACHABLE = 'Cannot reach the backend. Is it running on http://127.0.0.1:8000?'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response
  try {
    res = await fetch(path, init)
  } catch {
    throw new ApiError(UNREACHABLE)
  }
  if (!res.ok) {
    // The Vite dev proxy answers 502-504 itself when FastAPI is down.
    let message = res.status >= 502 && res.status <= 504 ? UNREACHABLE : `Request failed (${res.status})`
    try {
      const body = await res.json()
      if (typeof body.detail === 'string') message = body.detail
      else if (Array.isArray(body.detail)) message = body.detail.map((d: { msg: string }) => d.msg).join('; ')
    } catch {
      // keep the generic message
    }
    throw new ApiError(message)
  }
  return (await res.json()) as T
}

export const getKnowledge = () => request<Knowledge>('/api/knowledge')
export const getExamples = () => request<Example[]>('/api/examples')

export const harmonize = (measures: Note[][]) =>
  request<HarmonizeResponse>('/api/harmonize', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ measures }),
  })
