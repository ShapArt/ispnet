'use client'

import { useEffect, useMemo, useState } from 'react'
import { useParams } from 'next/navigation'
import Link from 'next/link'
import LayoutShell from '@/components/LayoutShell'
import { apiFetch } from '@/lib/api'

const nodeStatus: Record<string, string> = {
  active: 'активен',
  maintenance: 'обслуживание',
  degraded: 'деградация',
  offline: 'не в сети',
}

export default function NodeDetailsPage() {
  const params = useParams<{ id: string }>()
  const id = useMemo(() => params?.id, [params])

  const [node, setNode] = useState<any>(null)
  const [ports, setPorts] = useState<any[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!id) return
    ;(async () => {
      setError(null)
      try {
        const n = await apiFetch(`/api/noc/nodes/${id}`)
        const p = await apiFetch<any[]>(`/api/noc/nodes/${id}/ports`)
        setNode(n)
        setPorts(p)
      } catch {
        setError('Не удалось загрузить сетевой узел')
      }
    })()
  }, [id])

  return (
    <LayoutShell>
      <div className="text-sm text-[var(--muted)]">
        <Link href="/noc" className="hover:underline">NOC</Link> / узел
      </div>
      <div className="mt-2">
        <h1 className="text-[34px] font-semibold leading-[1.1] tracking-[0px]">{node?.name || 'Узел'}</h1>
        <div className="text-sm text-[var(--muted)] mt-1">{node ? `${node.node_type} · ${nodeStatus[node.status] || node.status}` : ''}</div>
      </div>

      {error && <div className="mt-4 text-[var(--danger)]">{error}</div>}

      {node && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 mt-6">
          <div className="lg:col-span-1 border border-[var(--border)] bg-[var(--panel)] rounded-[10px] p-4">
            <div className="text-sm text-[var(--muted)]">Параметры</div>
            <div className="mt-3 space-y-2 text-sm">
              <div><span className="text-[var(--muted)]">Локация:</span> {node.location || '—'}</div>
              <div><span className="text-[var(--muted)]">IP управления:</span> {node.mgmt_ip || '—'}</div>
            </div>
          </div>

          <div className="lg:col-span-2 border border-[var(--border)] bg-[var(--panel)] rounded-[10px] overflow-hidden">
            <div className="px-4 py-3 border-b border-[var(--border)] text-sm text-[var(--muted)]">Порты</div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="text-[var(--muted)]">
                  <tr>
                    <th className="text-left p-3">Имя</th>
                    <th className="text-left p-3">Тип</th>
                    <th className="text-left p-3">Статус</th>
                    <th className="text-left p-3">Скорость</th>
                  </tr>
                </thead>
                <tbody>
                  {ports.map((p) => (
                    <tr key={p.port_id} className="border-t border-[var(--border)]">
                      <td className="p-3 font-medium">{p.port_name}</td>
                      <td className="p-3">{p.port_type}</td>
                      <td className="p-3">{nodeStatus[p.status] || p.status}</td>
                      <td className="p-3">{p.speed_mbps ? `${p.speed_mbps} Мбит/с` : '—'}</td>
                    </tr>
                  ))}

                  {ports.length === 0 && (
                    <tr>
                      <td className="p-3 text-[var(--muted)]" colSpan={4}>Порты не найдены</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </LayoutShell>
  )
}
