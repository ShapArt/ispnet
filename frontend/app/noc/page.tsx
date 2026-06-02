'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import CopyableId from '@/components/CopyableId'
import EmptyState from '@/components/EmptyState'
import ErrorBanner from '@/components/ErrorBanner'
import LayoutShell from '@/components/LayoutShell'
import { LoadingSkeleton } from '@/components/LoadingSkeleton'
import { apiFetch } from '@/lib/api'

type Node = {
  node_id: string
  name: string
  node_type: string
  status: string
  mgmt_ip?: string
}

const nodeStatus: Record<string, string> = {
  active: 'активен',
  maintenance: 'обслуживание',
  degraded: 'деградация',
  offline: 'не в сети',
}

export default function NocPage() {
  const [nodes, setNodes] = useState<Node[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    ;(async () => {
      setLoading(true)
      setError(null)
      try {
        const data = await apiFetch<Node[]>('/api/noc/nodes')
        setNodes(data)
      } catch {
        setError('Не удалось загрузить данные NOC.')
      } finally {
        setLoading(false)
      }
    })()
  }, [])

  return (
    <LayoutShell>
      <div>
        <h1 className="text-[40px] font-semibold leading-[1.1] tracking-[0px]">NOC</h1>
        <div className="mt-2 text-[17px] text-[var(--muted)]">Инвентаризация сети и узлов доступа</div>
      </div>

      {error && <ErrorBanner message={error} />}

      {loading ? (
        <div className="mt-6">
          <LoadingSkeleton rows={4} />
        </div>
      ) : nodes.length === 0 ? (
        <div className="mt-6">
          <EmptyState title="Сетевые узлы не найдены" detail="Примените seed-данные, чтобы заполнить карту NOC." />
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-6">
          {nodes.map((n) => (
            <div key={n.node_id} className="rounded-[8px] border border-[var(--border)] bg-[var(--panel)] p-6">
              <div className="flex items-center justify-between gap-3">
                <div>
                  <div className="font-medium"><Link className="hover:underline" href={`/noc/nodes/${n.node_id}`}>{n.name}</Link></div>
                  <div className="mt-2"><CopyableId value={n.node_id} /></div>
                </div>
                <div className="badge">
                  {nodeStatus[n.status] || n.status}
                </div>
              </div>
              <div className="text-sm text-[var(--muted)] mt-3">{n.node_type}</div>
              <div className="text-sm mt-3">IP управления: {n.mgmt_ip || '-'}</div>
            </div>
          ))}
        </div>
      )}
    </LayoutShell>
  )
}
