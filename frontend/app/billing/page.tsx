'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import EmptyState from '@/components/EmptyState'
import ErrorBanner from '@/components/ErrorBanner'
import LayoutShell from '@/components/LayoutShell'
import DataPanel from '@/components/DataPanel'
import SectionHeader from '@/components/SectionHeader'
import { TableSkeletonRows } from '@/components/LoadingSkeleton'
import { apiFetch } from '@/lib/api'

type Invoice = { invoice_id: string; account_id: string; period_start: string; period_end: string; due_at: string; status: string; total_amount: number | string }
const statusLabels: Record<string, string> = { issued: 'выставлен', overdue: 'просрочен', paid: 'оплачен', canceled: 'аннулирован' }

export default function BillingPage() {
  const [items, setItems] = useState<Invoice[]>([])
  const [status, setStatus] = useState('')
  const [periodStart, setPeriodStart] = useState('2026-05-01')
  const [periodEnd, setPeriodEnd] = useState('2026-06-01')
  const [dueAt, setDueAt] = useState('2026-06-10')
  const [loading, setLoading] = useState(true)
  const [running, setRunning] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function load() {
    setLoading(true); setError(null)
    try {
      const qs = new URLSearchParams({ limit: '100' })
      if (status) qs.set('status', status)
      const data = await apiFetch<any>(`/api/billing/invoices?${qs.toString()}`)
      setItems(data.items || [])
    } catch (e: any) { setError(e?.message || 'Не удалось загрузить счета. Проверь роль operator/admin и применённый seed.') }
    finally { setLoading(false) }
  }
  useEffect(() => { void load() }, [])

  async function generate() {
    setRunning(true); setError(null)
    try {
      const qs = new URLSearchParams({ period_start: periodStart, period_end: periodEnd, due_at: dueAt })
      await apiFetch(`/api/billing/invoices/generate?${qs.toString()}`, { method: 'POST' })
      await load()
    } catch (e: any) { setError(e?.message || 'Не удалось сгенерировать счета. Нужна роль admin, а период не должен конфликтовать с уже созданными счетами.') }
    finally { setRunning(false) }
  }

  return <LayoutShell>
    <SectionHeader eyebrow="Биллинг" title="Начисления и счета" subtitle="Фильтруйте счета по статусу, выбирайте расчётный период и создавайте начисления для абонентов." />
    <DataPanel title="Расчётный период" badge="начисления">
      <div className="grid grid-cols-1 md:grid-cols-5 gap-3">
        <select value={status} onChange={(e) => setStatus(e.target.value)} className="input"><option value="">Все статусы</option><option value="issued">выставлен</option><option value="overdue">просрочен</option><option value="paid">оплачен</option><option value="canceled">аннулирован</option></select>
        <input type="date" value={periodStart} onChange={(e)=>setPeriodStart(e.target.value)} className="input" />
        <input type="date" value={periodEnd} onChange={(e)=>setPeriodEnd(e.target.value)} className="input" />
        <input type="date" value={dueAt} onChange={(e)=>setDueAt(e.target.value)} className="input" />
        <button className="btn" onClick={() => void generate()} disabled={running}>{running ? 'Создаём...' : 'Создать начисления'}</button>
      </div>
      <button className="btn-secondary mt-3" onClick={() => void load()}>Применить фильтр</button>
    </DataPanel>
    <div className="mt-5">
      <DataPanel title="Счета абонентов" badge={`${items.length} строк`}>
        {error && <ErrorBanner message={error} />}
        {loading ? <TableSkeletonRows rows={8} columns={6} /> : items.length ? <div className="table-wrap"><table><thead><tr><th>Счёт</th><th>Период</th><th>Срок</th><th>Статус</th><th>Сумма</th><th>Действие</th></tr></thead><tbody>{items.map((i) => <tr key={i.invoice_id}><td className="font-mono text-xs">{i.invoice_id.slice(0, 8)}</td><td>{i.period_start} — {i.period_end}</td><td>{i.due_at}</td><td><span className="badge">{statusLabels[i.status] || i.status}</span></td><td><b>{Number(i.total_amount).toLocaleString('ru-RU')} ₽</b></td><td><Link className="text-link" href={`/billing/invoices/${i.invoice_id}`}>детали →</Link></td></tr>)}</tbody></table></div> : <EmptyState title="Счета не найдены" detail="Выберите период начисления или проверьте загруженные тестовые данные." />}
      </DataPanel>
    </div>
  </LayoutShell>
}
