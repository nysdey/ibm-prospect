import type { TerritoryResponse } from '../types'

const BASE = import.meta.env.VITE_API_URL ?? 'http://localhost:8000/api'

// ── Agent ─────────────────────────────────────────────────────────────────

export async function sendChat(message: string, sessionId?: string) {
  const res = await fetch(`${BASE}/agent/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, session_id: sessionId }),
  })
  if (!res.ok) throw new Error(`Chat failed: ${res.statusText}`)
  return res.json()
}

export async function getSessions() {
  const res = await fetch(`${BASE}/agent/sessions`)
  if (!res.ok) throw new Error('Failed to load sessions')
  return res.json()
}

// ── Accounts ──────────────────────────────────────────────────────────────

export async function getTerritory(params?: {
  bucket?: string
  industry?: string
  search?: string
  limit?: number
  offset?: number
}): Promise<TerritoryResponse> {
  const qs = new URLSearchParams()
  if (params?.bucket) qs.set('bucket', params.bucket)
  if (params?.industry) qs.set('industry', params.industry)
  if (params?.search) qs.set('search', params.search)
  if (params?.limit) qs.set('limit', String(params.limit))
  if (params?.offset) qs.set('offset', String(params.offset))
  const res = await fetch(`${BASE}/accounts/?${qs}`)
  if (!res.ok) throw new Error('Failed to load territory')
  return res.json()
}

export async function importAccounts(file: File) {
  const form = new FormData()
  form.append('file', file)
  const res = await fetch(`${BASE}/accounts/import`, { method: 'POST', body: form })
  if (!res.ok) throw new Error(`Import failed: ${res.statusText}`)
  return res.json()
}

export async function overrideBucket(accountId: string, bucket: string, reason?: string) {
  const qs = new URLSearchParams({ bucket })
  if (reason) qs.set('reason', reason)
  const res = await fetch(`${BASE}/accounts/${accountId}/bucket?${qs}`, { method: 'PATCH' })
  if (!res.ok) throw new Error('Override failed')
  return res.json()
}
