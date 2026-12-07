async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch('/v1/vendor/daily_note' + path, init)
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    throw new Error(typeof data.detail === 'string' ? data.detail : '操作失敗，請稍後再試。')
  }
  return data as T
}

const json = (method: string, body: unknown): RequestInit => ({
  method,
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(body),
})

export async function listNotes(): Promise<string[]> {
  const data = await call<{ days: string[] }>('/notes')
  return data.days
}

export async function saveNote(day: string, text: string): Promise<void> {
  await call<{ ok: boolean }>('/note', json('PUT', { day, text }))
}

export async function summarize(day: string): Promise<string> {
  const data = await call<{ summary: string }>('/summary', json('POST', { day }))
  return data.summary
}
