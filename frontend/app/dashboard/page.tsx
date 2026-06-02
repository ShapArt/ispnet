'use client'

import { useEffect, useState } from 'react'
import EmptyState from '@/components/EmptyState'
import ErrorBanner from '@/components/ErrorBanner'
import LayoutShell from '@/components/LayoutShell'
import { LoadingSkeleton } from '@/components/LoadingSkeleton'
import StatCard from '@/components/StatCard'
import DataPanel from '@/components/DataPanel'
import { apiFetch } from '@/lib/api'

export default function Dashboard() {
  const [stats, setStats] = useState<any>(null)
  const [sla, setSla] = useState<any[]>([])
  const [ports, setPorts] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    ;(async () => {
      setLoading(true)
      setError(null)
      try {
        const [kpi, queue, portUtil] = await Promise.all([
          apiFetch<any>('/api/reports/dashboard'),
          apiFetch<any[]>('/api/reports/ticket-sla?limit=8'),
          apiFetch<any[]>('/api/reports/port-utilization'),
        ])
        setStats(kpi)
        setSla(queue)
        setPorts(portUtil)
      } catch {
        setError('API недоступен или у текущей роли нет прав. Проверь backend, БД и токен.')
      } finally {
        setLoading(false)
      }
    })()
  }, [])

  return (
    <LayoutShell>
      <div className="topbar">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="text-sm text-[var(--muted)]">операции провайдера / текущие показатели</div>
            <h1 className="text-2xl font-bold">Центр управления провайдером</h1>
          </div>
          <div className="badge">CRM + Биллинг + NOC + Аудит</div>
        </div>
      </div>

      <section className="fade-in">
        <div className="dashboard-hero-card card relative overflow-hidden p-0">
          <div className="hero-grid" />
          <div className="dashboard-hero-copy relative z-10">
            <div className="badge mb-4">единая операционная панель</div>
            <h2 className="text-display-lg">
              Система связывает абонентов, счета, обращения и сетевую инфраструктуру.
            </h2>
            <p className="mt-4 text-lg text-[var(--muted-strong)]">
              В проекте показан полный путь услуги: тариф → заявка → договор → порт → счёт → обращение → SLA → аудит.
            </p>
          </div>
          <div className="dashboard-hero-media">
            <img src="/fiber-rack-mono.jpg" alt="Оптическая стойка провайдера" />
          </div>
        </div>

        {error && <div className="mt-5"><ErrorBanner message={error} /></div>}

        {loading ? (
          <div className="mt-8"><LoadingSkeleton rows={7} /></div>
        ) : (
          <>
            <div className="mt-6 grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
              <StatCard label="Абоненты" value={stats?.customers_total ?? 0} hint="в CRM" />
              <StatCard label="Активные договоры" value={stats?.active_contracts ?? 0} hint="обслуживаются" tone="ok" />
              <StatCard label="Открытые заявки" value={stats?.open_tickets ?? 0} hint="очередь поддержки" tone="warn" />
              <StatCard label="SLA нарушен" value={stats?.sla_breached ?? 0} hint="требуют реакции" tone={Number(stats?.sla_breached || 0) > 0 ? 'danger' : 'ok'} />
              <StatCard label="Счета к оплате" value={`${Number(stats?.invoice_open_amount || 0).toLocaleString('ru-RU')} ₽`} hint="дебиторская нагрузка" />
              <StatCard label="Проблемные узлы" value={stats?.problematic_nodes ?? 0} hint="здоровье NOC" tone="warn" />
            </div>

            <div className="mt-6 grid grid-cols-1 gap-4 xl:grid-cols-2">
              <DataPanel title="Очередь SLA" badge={`${sla.length} записей`}>
                {sla.length ? (
                  <div className="table-wrap">
                    <table>
                      <thead><tr><th>Заявка</th><th>Приоритет</th><th>Статус</th><th>Осталось</th></tr></thead>
                      <tbody>
                        {sla.map((t) => (
                          <tr key={t.ticket_id}>
                            <td>{t.subject}</td>
                            <td>{t.priority}</td>
                            <td>{t.status}</td>
                            <td>{t.minutes_to_sla} мин.</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : <EmptyState title="SLA-рисков нет" description="Все активные заявки укладываются в целевые окна." />}
              </DataPanel>

              <DataPanel title="Загрузка портов" badge="NOC">
                {ports.length ? (
                  <div className="grid gap-3">
                    {ports.slice(0, 8).map((p) => (
                      <div key={p.node_id || p.name} className="panel-soft p-4">
                        <div className="mb-2 flex items-center justify-between gap-3">
                          <b>{p.name}</b>
                          <span className="text-sm text-[var(--muted)]">{p.used_ports}/{p.total_ports}</span>
                        </div>
                        <div className="progress-track">
                          <div className="progress-fill" style={{ width: `${Math.min(100, Number(p.utilization_percent || 0))}%` }} />
                        </div>
                      </div>
                    ))}
                  </div>
                ) : <EmptyState title="Нет данных NOC" description="Примени seed-скрипты и проверь представление port utilization." />}
              </DataPanel>
            </div>
          </>
        )}
      </section>
    </LayoutShell>
  )
}
