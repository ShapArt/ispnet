'use client'
import { useEffect, useState } from 'react'
import LayoutShell from '@/components/LayoutShell'
import SectionHeader from '@/components/SectionHeader'
import DataPanel from '@/components/DataPanel'
import ErrorBanner from '@/components/ErrorBanner'
import { apiFetch } from '@/lib/api'

export default function ReportsPage() {
  const [customers, setCustomers] = useState<any[]>([])
  const [tickets, setTickets] = useState<any[]>([])
  const [error, setError] = useState<string | null>(null)
  useEffect(() => { ;(async () => {
    try {
      const c = await apiFetch<any>('/api/reports/customer-360?limit=30')
      const t = await apiFetch<any[]>('/api/reports/ticket-sla?limit=30')
      setCustomers(c.items || [])
      setTickets(t || [])
    } catch { setError('Отчёты доступны для ролей admin/operator/engineer. Проверь логин и seed.') }
  })() }, [])
  return <LayoutShell>
    <div className="topbar"><SectionHeader eyebrow="Отчётность" title="Отчёты и контрольные представления" subtitle="Представления PostgreSQL: абонент 360, очередь SLA, загрузка портов и KPI панели управления." /></div>
    {error && <ErrorBanner message={error} />}
    <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
      <DataPanel title="Абонент 360" badge="CRM + Биллинг + Поддержка">
        <div className="grid gap-3">{customers.map((c) => <div key={c.customer_id} className="panel-soft p-4">
          <div className="flex justify-between gap-3"><b>{c.full_name}</b><span className="badge">{c.connection_status || 'нет подключения'}</span></div>
          <div className="mt-2 text-sm text-[var(--muted)]">договоров: {c.contracts_count} · открытых заявок: {c.open_tickets} · баланс: {Number(c.current_balance || 0).toLocaleString('ru-RU')} ₽</div>
        </div>)}</div>
      </DataPanel>
      <DataPanel title="SLA-радар" badge="риск поддержки">
        <div className="grid gap-3">{tickets.map((t) => <div key={t.ticket_id} className="panel-soft p-4">
          <div className="flex justify-between gap-3"><b>{t.subject}</b><span className="badge">{t.sla_state}</span></div>
          <div className="mt-2 text-sm text-[var(--muted)]">{t.customer_name || '—'} · {t.priority} · срок: {new Date(t.due_at).toLocaleString('ru-RU')}</div>
        </div>)}</div>
      </DataPanel>
    </div>
  </LayoutShell>
}
