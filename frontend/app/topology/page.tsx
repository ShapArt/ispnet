'use client'

import { useEffect, useMemo, useState } from 'react'
import LayoutShell from '@/components/LayoutShell'
import SectionHeader from '@/components/SectionHeader'
import DataPanel from '@/components/DataPanel'
import ErrorBanner from '@/components/ErrorBanner'
import EmptyState from '@/components/EmptyState'
import { apiFetch } from '@/lib/api'

const fallbackNodes = [
  { id: 'msk-core', name: 'Москва Core', node_type: 'core', status: 'up', load: 42, metro: 'Москва' },
  { id: 'spb-pop', name: 'СПб PoP', node_type: 'pop', status: 'up', load: 31, metro: 'Санкт‑Петербург' },
  { id: 'kzn-access', name: 'Казань Access', node_type: 'access', status: 'degraded', load: 68, metro: 'Казань' },
]

function statusLabel(status: string) {
  return status === 'up' ? 'в работе' : status === 'degraded' ? 'деградация' : status === 'down' ? 'авария' : status
}

function statusTone(status: string) {
  return status === 'down' ? 'status-danger' : status === 'degraded' ? 'status-warn' : 'status-ok'
}

export default function TopologyPage() {
  const [data, setData] = useState<any | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    ;(async () => {
      try {
        setData(await apiFetch<any>('/api/provisioning/topology'))
      } catch (e: any) {
        setError(e?.message || 'Топология сети недоступна для текущей роли или backend не отвечает.')
      }
    })()
  }, [])

  const nodes = useMemo(() => {
    const raw = data?.nodes?.length ? data.nodes : fallbackNodes
    return raw.slice(0, 6).map((n: any, index: number) => ({
      id: n.id || n.node_id || String(index),
      name: n.name || ['Москва Core', 'СПб PoP', 'Казань Access'][index] || `Узел ${index + 1}`,
      node_type: n.node_type || n.type || 'node',
      status: n.status || 'up',
      load: Number(n.customer_port_load_percent ?? n.load ?? (index + 2) * 14),
      metro: n.metro || n.city || ['Москва', 'Санкт‑Петербург', 'Казань'][index] || 'регион',
    }))
  }, [data])

  const capacity = data?.capacity || []
  const core = nodes[0]
  const satellites = nodes.slice(1)

  return (
    <LayoutShell>
      <SectionHeader
        eyebrow="NOC / Topology"
        title="Карта сети"
        subtitle="Чистая схема уровня продукта: ядро, региональные узлы, access-зоны и загрузка портов без псевдо‑3D и наложений."
      />
      {error && <ErrorBanner message={error} />}

      <DataPanel title="Магистральная схема" badge={`${nodes.length} узла`}>
        <div className="topology-canvas">
          <div className="topology-core-card">
            <div className="badge status-ok">ядро</div>
            <div className="mt-4 text-display-lg">{core?.name || 'ISPNet Core'}</div>
            <p className="mt-3 text-body text-[var(--muted)]">Маршрутизация, агрегация и контроль состояния сети.</p>
          </div>

          <div className="topology-node-grid">
            {satellites.map((n: any) => (
              <article key={n.id} className="topology-node-card hover-lift">
                <div className={`badge ${statusTone(n.status)}`}>{statusLabel(n.status)}</div>
                <h3 className="mt-4 text-tagline">{n.name}</h3>
                <p className="text-caption text-[var(--muted)]">{n.metro} · {n.node_type}</p>
                <div className="mt-5">
                  <div className="mb-2 flex justify-between text-caption"><span>Загрузка портов</span><b>{n.load}%</b></div>
                  <div className="progress-track"><div className="progress-fill" style={{ width: `${Math.min(n.load, 100)}%` }} /></div>
                </div>
              </article>
            ))}
          </div>
        </div>
      </DataPanel>

      <div className="mt-5 grid grid-cols-1 gap-5 xl:grid-cols-2">
        <DataPanel title="Узлы" badge="инвентаризация">
          {nodes.length ? (
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
              {nodes.map((n: any) => (
                <div key={n.id} className="rounded-[22px] border border-[var(--hairline)] bg-white p-5 transition-transform duration-200 hover:-translate-y-0.5">
                  <div className={`badge ${statusTone(n.status)}`}>{statusLabel(n.status)}</div>
                  <div className="mt-3 text-tagline">{n.name}</div>
                  <div className="mt-1 text-caption text-[var(--muted)]">{n.node_type}</div>
                </div>
              ))}
            </div>
          ) : <EmptyState title="Узлы не найдены" detail="Примени seed или проверь права роли engineer/admin." />}
        </DataPanel>

        <DataPanel title="Загрузка портов" badge="capacity">
          <div className="space-y-4">
            {(capacity.length ? capacity : nodes).map((c: any) => {
              const load = Number(c.customer_port_load_percent ?? c.load ?? 0)
              return (
                <div key={c.node_id || c.id || c.name}>
                  <div className="mb-2 flex justify-between text-sm"><span>{c.name}</span><span className="text-[var(--muted)]">{load}%</span></div>
                  <div className="progress-track"><div className="progress-fill" style={{ width: `${Math.min(load, 100)}%` }} /></div>
                </div>
              )
            })}
          </div>
        </DataPanel>
      </div>
    </LayoutShell>
  )
}
