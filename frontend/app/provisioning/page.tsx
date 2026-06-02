'use client'
import { useEffect, useState } from 'react'
import LayoutShell from '@/components/LayoutShell'
import SectionHeader from '@/components/SectionHeader'
import DataPanel from '@/components/DataPanel'
import ErrorBanner from '@/components/ErrorBanner'
import { apiFetch } from '@/lib/api'

const statusRu: Record<string,string> = { done: 'выполнено', pending: 'ожидает', failed: 'ошибка', running: 'в работе' }

export default function ProvisioningPage() {
  const [tasks, setTasks] = useState<any[]>([])
  const [error, setError] = useState<string | null>(null)
  useEffect(() => { (async () => { try { setTasks(await apiFetch<any[]>('/api/provisioning/tasks')) } catch { setError('Задачи подключения недоступны для текущей роли или backend не отвечает.') } })() }, [])
  return <LayoutShell>
    <SectionHeader eyebrow="Жизненный цикл услуги" title="Очередь подключений" subtitle="Путь услуги после заявки: договор, резервирование порта, назначение VLAN/IP и активация тарифа." />
    {error && <ErrorBanner message={error} />}
    <DataPanel title="Задачи активации" badge={`${tasks.length} задач`}>
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">{tasks.map(t => <article key={t.provisioning_task_id} className="panel-soft hover-lift"><div className="flex justify-between gap-3"><b>{t.contract_no}</b><span className="badge status-ok">{statusRu[t.status] || t.status}</span></div><div className="text-body mt-2">{t.customer_name}</div><div className="mt-4 grid grid-cols-2 gap-3 text-caption"><div><b>Действие</b><br />{t.request_payload?.action || 'activate_service'}</div><div><b>Тариф</b><br />{t.request_payload?.tariff || '—'}</div><div><b>IPv4</b><br />{t.result_payload?.ipv4 || '—'}</div><div><b>VLAN</b><br />{t.result_payload?.vlan_id || '—'}</div></div></article>)}</div>
    </DataPanel>
  </LayoutShell>
}
