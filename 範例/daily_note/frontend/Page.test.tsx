import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'

vi.mock('./api', () => ({
  listNotes: vi.fn(),
  saveNote: vi.fn(),
  summarize: vi.fn(),
}))

import * as api from './api'
import Page from './Page'

const DAY = /^\d{4}-\d{2}-\d{2}$/

beforeEach(() => {
  vi.mocked(api.saveNote).mockReset()
  vi.mocked(api.summarize).mockReset()
})
afterEach(cleanup)

function write(text: string) {
  fireEvent.change(screen.getByRole('textbox'), { target: { value: text } })
}

it('儲存後呼叫 saveNote 並顯示已儲存', async () => {
  vi.mocked(api.saveNote).mockResolvedValue()
  render(<Page locked={false} />)
  write('完成報價單')
  fireEvent.click(screen.getByRole('button', { name: '儲存' }))
  await screen.findByText('已儲存')
  expect(api.saveNote).toHaveBeenCalledWith(expect.stringMatching(DAY), '完成報價單')
})

it('儲存失敗時用 role="alert" 顯示原因', async () => {
  vi.mocked(api.saveNote).mockRejectedValue(new Error('這天的內容太長，無法儲存。請刪減內容後再儲存。'))
  render(<Page locked={false} />)
  write('很長的內容')
  fireEvent.click(screen.getByRole('button', { name: '儲存' }))
  const alert = await screen.findByRole('alert')
  expect(alert.textContent).toContain('太長')
})

it('整理摘要先顯示確認，確認後才呼叫 summarize 並顯示結果', async () => {
  vi.mocked(api.summarize).mockResolvedValue('- 完成報價單')
  render(<Page locked={false} />)
  fireEvent.click(screen.getByRole('button', { name: '整理摘要（會扣點）' }))
  expect(screen.getByText(/會扣點數/)).toBeTruthy()
  expect(api.summarize).not.toHaveBeenCalled()
  fireEvent.click(screen.getByRole('button', { name: '確認送出' }))
  await waitFor(() => expect(screen.getByText('- 完成報價單')).toBeTruthy())
  expect(api.summarize).toHaveBeenCalledWith(expect.stringMatching(DAY))
})

it('locked 時兩顆按鈕都停用', () => {
  render(<Page locked={true} />)
  write('有內容也不能儲存')
  const save = screen.getByRole('button', { name: '儲存' }) as HTMLButtonElement
  const sum = screen.getByRole('button', { name: '整理摘要（會扣點）' }) as HTMLButtonElement
  expect(save.disabled).toBe(true)
  expect(sum.disabled).toBe(true)
})

it('儲存進行中按鈕停用並顯示「儲存中…」，避免連點重複送出', async () => {
  let done!: () => void
  vi.mocked(api.saveNote).mockReturnValue(new Promise<void>((r) => (done = r)))
  render(<Page locked={false} />)
  write('完成報價單')
  fireEvent.click(screen.getByRole('button', { name: '儲存' }))
  const busy = (await screen.findByRole('button', { name: '儲存中…' })) as HTMLButtonElement
  expect(busy.disabled).toBe(true)
  fireEvent.click(busy)
  expect(api.saveNote).toHaveBeenCalledTimes(1)
  done()
  await screen.findByText('已儲存')
  expect((screen.getByRole('button', { name: '儲存' }) as HTMLButtonElement).disabled).toBe(false)
})

it('確認面板開著時 locked 變成 true，「確認送出」要停用', () => {
  const { rerender } = render(<Page locked={false} />)
  fireEvent.click(screen.getByRole('button', { name: '整理摘要（會扣點）' }))
  const confirm = () => screen.getByRole('button', { name: '確認送出' }) as HTMLButtonElement
  expect(confirm().disabled).toBe(false)
  rerender(<Page locked={true} />)
  expect(confirm().disabled).toBe(true)
})

it('再次整理失敗時不留著上一次的摘要', async () => {
  vi.mocked(api.summarize).mockResolvedValueOnce('- 舊摘要').mockRejectedValueOnce(new Error('整理失敗，請稍後再試。'))
  render(<Page locked={false} />)
  for (let i = 0; i < 2; i++) {
    fireEvent.click(screen.getByRole('button', { name: '整理摘要（會扣點）' }))
    fireEvent.click(screen.getByRole('button', { name: '確認送出' }))
    if (i === 0) await screen.findByText('- 舊摘要')
  }
  await screen.findByRole('alert')
  expect(screen.queryByText('- 舊摘要')).toBeNull()
})
