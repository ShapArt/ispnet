'use client'
import { useEffect, useState } from 'react'
import LayoutShell from '@/components/LayoutShell'
import SectionHeader from '@/components/SectionHeader'
import { apiFetch } from '@/lib/api'

const invoiceStatus: Record<string, string> = {
  issued: 'выставлен',
  overdue: 'просрочен',
  paid: 'оплачен',
  canceled: 'отменён',
}

const ticketStatus: Record<string, string> = {
  new: 'новая',
  in_progress: 'в работе',
  waiting_customer: 'ждём абонента',
  resolved: 'решена',
  closed: 'закрыта',
}

const priorityLabel: Record<string, string> = {
  low: 'низкий',
  medium: 'средний',
  high: 'высокий',
  critical: 'критический',
}

export default function PortalPage() {
  const [me, setMe] = useState<any>(null)
  const [invoices, setInvoices] = useState<any[]>([])
  const [tickets, setTickets] = useState<any[]>([])
  const [error, setError] = useState<string | null>(null)
  useEffect(() => {
    ;(async () => {
      try {
        const [m, inv, t] = await Promise.all([apiFetch<any>('/api/portal/me'), apiFetch<any[]>('/api/portal/invoices'), apiFetch<any[]>('/api/portal/tickets')])
        setMe(m); setInvoices(inv); setTickets(t)
      } catch { setError('Войди как ivanov@isp.local / ivanov, чтобы открыть личный кабинет абонента.') }
    })()
  }, [])
  return <LayoutShell>
    <SectionHeader title="Личный кабинет абонента" subtitle="Клиентская часть с объектной авторизацией: абонент видит только свои счета, заявки и профиль." />
    {error && <div className="card mt-5 p-4 text-[var(--warn)]">{error}</div>}
    {me && <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-6">
      <div className="card p-6 md:col-span-2"><div className="text-sm text-[var(--muted)]">Профиль</div><div className="mt-1 text-[28px] leading-[1.14]">{me.full_name}</div><div className="text-sm text-[var(--muted)] mt-2">{me.address}</div></div>
      <div className="card p-6"><div className="text-sm text-[var(--muted)]">Баланс</div><div className="mt-1 text-[40px] font-semibold leading-[1.1]">{Number(me.current_balance).toLocaleString('ru-RU')} ₽</div></div>
    </div>}
    <div className="grid grid-cols-1 xl:grid-cols-2 gap-5 mt-6">
      <div className="card p-6"><h2 className="mb-3 text-[21px] font-semibold leading-[1.19] tracking-[0px]">Счета</h2>{invoices.map(i => <div key={i.invoice_id} className="py-3 border-b border-[var(--border)] last:border-0"><div>{Number(i.total_amount).toLocaleString('ru-RU')} ₽ · {invoiceStatus[i.status] || i.status}</div><div className="text-xs text-[var(--muted)]">{i.period_start} - {i.period_end}</div></div>)}</div>
      <div className="card p-6"><h2 className="mb-3 text-[21px] font-semibold leading-[1.19] tracking-[0px]">Заявки</h2>{tickets.map(t => <div key={t.ticket_id} className="py-3 border-b border-[var(--border)] last:border-0"><div>{t.subject}</div><div className="text-xs text-[var(--muted)]">{ticketStatus[t.status] || t.status} · {priorityLabel[t.priority] || t.priority}</div></div>)}</div>
    </div>
  </LayoutShell>
}
