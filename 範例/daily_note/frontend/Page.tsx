import { useState } from 'react'
import { saveNote, summarize } from './api'

function today(): string {
  const d = new Date()
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

const message = (e: unknown) => (e instanceof Error ? e.message : '操作失敗，請稍後再試。')

export default function Page({
  locked,
  onBalance,
}: {
  locked: boolean
  onBalance?: (balance: number) => void
}) {
  const day = today()
  const [text, setText] = useState('')
  const [saved, setSaved] = useState(false)
  const [saving, setSaving] = useState(false)
  const [saveError, setSaveError] = useState('')
  const [confirming, setConfirming] = useState(false)
  const [busy, setBusy] = useState(false)
  const [summary, setSummary] = useState('')
  const [summaryError, setSummaryError] = useState('')

  async function onSave() {
    setSaved(false)
    setSaveError('')
    setSaving(true)
    try {
      await saveNote(day, text)
      setSaved(true)
    } catch (e) {
      setSaveError(message(e))
    } finally {
      setSaving(false)
    }
  }

  async function onConfirm() {
    setConfirming(false)
    setSummary('')
    setSummaryError('')
    setBusy(true)
    try {
      setSummary(await summarize(day))
    } catch (e) {
      setSummaryError(message(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-4 p-4">
      <section className="space-y-3 rounded-lg bg-muted p-4">
        <h2 className="text-lg font-semibold text-primary">步驟一　寫下今天的重點</h2>
        <p className="text-sm text-muted-foreground">日期：{day}</p>
        <textarea
          className="h-32 w-full rounded-md border p-2"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="今天完成了什麼？"
        />
        <button
          className="rounded-md bg-primary px-4 py-2 text-primary-foreground disabled:opacity-50"
          disabled={locked || saving || !text.trim()}
          onClick={onSave}
        >
          {saving ? '儲存中…' : '儲存'}
        </button>
        {saved && <p className="text-sm text-primary">已儲存</p>}
        {saveError && (
          <p role="alert" className="text-sm text-destructive">
            {saveError}
          </p>
        )}
      </section>

      <section className="space-y-3 rounded-lg bg-muted p-4">
        <h2 className="text-lg font-semibold text-primary">步驟二　整理成摘要</h2>
        <button
          className="rounded-md bg-primary px-4 py-2 text-primary-foreground disabled:opacity-50"
          disabled={locked || busy}
          onClick={() => setConfirming(true)}
        >
          整理摘要（會扣點）
        </button>
        {confirming && (
          <div className="space-y-2 rounded-md border p-3">
            <p className="text-sm">這次整理會扣點數，確定要送出嗎？</p>
            <button
              className="mr-2 rounded-md border px-3 py-1 disabled:opacity-50"
              disabled={locked}
              onClick={onConfirm}
            >
              確認送出
            </button>
            <button className="rounded-md border px-3 py-1" onClick={() => setConfirming(false)}>
              取消
            </button>
          </div>
        )}
        {busy && <p className="text-sm text-muted-foreground">整理中…</p>}
        {summary && <pre className="whitespace-pre-wrap text-sm">{summary}</pre>}
        {summaryError && (
          <p role="alert" className="text-sm text-destructive">
            {summaryError}
          </p>
        )}
      </section>
    </div>
  )
}
