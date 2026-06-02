'use client'
import { useEffect, useState } from 'react'
import LayoutShell from '@/components/LayoutShell'
import SectionHeader from '@/components/SectionHeader'
import { apiFetch } from '@/lib/api'

export default function AuditPage() {
  const [items, setItems] = useState<any[]>([])
  const [outbox, setOutbox] = useState<any[]>([])
  const [error, setError] = useState<string | null>(null)
  useEffect(() => {
    ;(async () => {
      try {
        const [a, o] = await Promise.all([apiFetch<any>('/api/audit?limit=25'), apiFetch<any[]>('/api/notifications/outbox?limit=25')])
        setItems(a.items || []); setOutbox(o)
      } catch { setError('Нужна роль администратора. Войдите под admin@isp.local и повторите открытие страницы.') }
    })()
  }, [])
  return <LayoutShell>
    <SectionHeader title="Аудит и outbox" subtitle="Слой прослеживаемости для защиты: кто, когда и какую сущность изменил." />
    {error && <div className="mt-4 text-[var(--danger)]">{error}</div>}
    <div className="grid grid-cols-1 xl:grid-cols-2 gap-5 mt-6">
      <div className="card p-6"><h2 className="mb-4 text-[21px] font-semibold leading-[1.19] tracking-[0px]">Журнал аудита</h2><div className="space-y-2">{items.map((x:any) => <div key={x.audit_id} className="rounded-[8px] border border-[var(--border)] bg-[var(--panel2)] p-3"><div className="text-sm">{x.action} · {x.entity}</div><div className="text-xs text-[var(--muted)]">{x.created_at}</div></div>)}</div></div>
      <div className="card p-6"><h2 className="mb-4 text-[21px] font-semibold leading-[1.19] tracking-[0px]">Транзакционный outbox</h2><div className="space-y-2">{outbox.map((x:any) => <div key={x.outbox_event_id} className="rounded-[8px] border border-[var(--border)] bg-[var(--panel2)] p-3"><div className="text-sm">{x.event_type}</div><div className="text-xs text-[var(--muted)]">{x.status} · {x.aggregate_type}</div></div>)}</div></div>
    </div>
  </LayoutShell>
}
