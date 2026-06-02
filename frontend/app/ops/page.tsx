'use client'
import { useEffect, useState } from 'react'
import LayoutShell from '@/components/LayoutShell'
import SectionHeader from '@/components/SectionHeader'
import DataPanel from '@/components/DataPanel'
import ErrorBanner from '@/components/ErrorBanner'
import { apiFetch } from '@/lib/api'

const statusLabel: Record<string, string> = {
  ok: 'норма',
  warning: 'внимание',
  failed: 'ошибка',
  success: 'успешно',
  running: 'в работе',
  queued: 'в очереди',
}

const riskLabel: Record<string, string> = {
  low: 'низкий',
  medium: 'средний',
  high: 'высокий',
  critical: 'критический',
}

export default function OpsPage() {
  const [health, setHealth] = useState<any[]>([])
  const [jobs, setJobs] = useState<any[]>([])
  const [changes, setChanges] = useState<any[]>([])
  const [error, setError] = useState<string | null>(null)
  useEffect(() => { (async () => {
    try {
      const [h, j, c] = await Promise.all([apiFetch<any[]>('/api/ops/health-matrix'), apiFetch<any[]>('/api/ops/jobs'), apiFetch<any[]>('/api/ops/changes')])
      setHealth(h); setJobs(j); setChanges(c)
    } catch { setError('Раздел эксплуатации недоступен для текущей роли или backend не отвечает.') }
  })() }, [])
  return <LayoutShell>
    <SectionHeader eyebrow="Эксплуатация" title="Оперативная панель" subtitle="Здоровье сервисов, фоновые задания и журнал изменений для защиты курсового проекта как полноценной системы." />
    {error && <ErrorBanner message={error} />}
    <div className="grid grid-cols-1 xl:grid-cols-3 gap-5 mt-6">
      <DataPanel title="Здоровье сервисов" badge="матрица"><div className="space-y-3">{health.map(h => <div key={h.component} className="rounded-[10px] border border-[var(--border)] p-3 flex justify-between"><span>{h.component}</span><span className={`badge ${h.status === 'ok' ? 'text-emerald-300' : 'text-yellow-300'}`}>{statusLabel[h.status] || h.status}</span></div>)}</div></DataPanel>
      <DataPanel title="Фоновые задания" badge="планировщик"><div className="space-y-3">{jobs.map(j => <div key={j.job_run_id} className="rounded-[10px] border border-[var(--border)] p-3"><div className="flex justify-between"><b>{j.job_name}</b><span className="badge">{statusLabel[j.status] || j.status}</span></div><div className="text-xs text-[var(--muted)] mt-1">{new Date(j.started_at).toLocaleString('ru-RU')}</div></div>)}</div></DataPanel>
      <DataPanel title="Заявки на изменения" badge="риск"><div className="space-y-3">{changes.map(c => <div key={c.change_request_id} className="rounded-[10px] border border-[var(--border)] p-3"><div className="font-medium">{c.title}</div><div className="text-xs text-[var(--muted)] mt-1">{statusLabel[c.status] || c.status} · риск: {riskLabel[c.risk] || c.risk}</div></div>)}</div></DataPanel>
    </div>
  </LayoutShell>
}
