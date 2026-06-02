'use client'

import { useEffect, useMemo, useState } from 'react'
import { useParams } from 'next/navigation'
import Link from 'next/link'
import LayoutShell from '@/components/LayoutShell'
import { apiFetch } from '@/lib/api'

const typeLabel: Record<string, string> = {
  individual: 'физлицо',
  business: 'юрлицо',
}

const contractStatus: Record<string, string> = {
  active: 'активен',
  suspended: 'приостановлен',
  closed: 'закрыт',
  draft: 'черновик',
}

export default function CustomerDetailsPage() {
  const params = useParams<{ id: string }>()
  const id = useMemo(() => params?.id, [params])

  const [customer, setCustomer] = useState<any>(null)
  const [contracts, setContracts] = useState<any[]>([])
  const [connectionsByContract, setConnectionsByContract] = useState<Record<string, any[]>>({})
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!id) return
    ;(async () => {
      setError(null)
      try {
        const c = await apiFetch(`/api/customers/${id}`)
        setCustomer(c)
        const cl = await apiFetch<any>(`/api/contracts?customer_id=${encodeURIComponent(id)}&limit=100`)
        setContracts(cl.items || [])

        // Connections are optional in this view; keep the profile useful even if one lookup fails.
        const map: Record<string, any[]> = {}
        for (const ct of cl.items || []) {
          try {
            map[ct.contract_id] = await apiFetch<any[]>(`/api/contracts/${ct.contract_id}/connections`)
          } catch {
            map[ct.contract_id] = []
          }
        }
        setConnectionsByContract(map)
      } catch {
        setError('Не удалось загрузить карточку абонента')
      }
    })()
  }, [id])

  return (
    <LayoutShell>
      <div className="flex items-center justify-between gap-4 flex-wrap">
        <div>
          <div className="text-sm text-[var(--muted)]">
            <Link href="/customers" className="hover:underline">Абоненты</Link> / карточка
          </div>
          <h1 className="mt-1 text-[34px] font-semibold leading-[1.1] tracking-[0px]">{customer?.full_name || 'Абонент'}</h1>
        </div>
      </div>

      {error && <div className="mt-4 text-[var(--danger)]">{error}</div>}

      {customer && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 mt-6">
          <div className="lg:col-span-1 border border-[var(--border)] bg-[var(--panel)] rounded-[10px] p-4">
            <div className="text-sm text-[var(--muted)]">Профиль</div>
            <div className="mt-3 space-y-2 text-sm">
              <div><span className="text-[var(--muted)]">Тип:</span> {typeLabel[customer.customer_type] || customer.customer_type}</div>
              <div><span className="text-[var(--muted)]">Телефон:</span> {customer.phone || '—'}</div>
              <div><span className="text-[var(--muted)]">Эл. почта:</span> {customer.email || '—'}</div>
              <div className="pt-2"><span className="text-[var(--muted)]">Адрес:</span><div className="mt-1">{customer.address || '—'}</div></div>
            </div>
          </div>

          <div className="lg:col-span-2 border border-[var(--border)] bg-[var(--panel)] rounded-[10px] overflow-hidden">
            <div className="px-4 py-3 border-b border-[var(--border)] text-sm text-[var(--muted)]">Договоры</div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="text-[var(--muted)]">
                  <tr>
                    <th className="text-left p-3">Номер договора</th>
                    <th className="text-left p-3">Статус</th>
                    <th className="text-left p-3">Подписан</th>
                    <th className="text-left p-3">Подключения</th>
                  </tr>
                </thead>
                <tbody>
                  {contracts.map((ct) => (
                    <tr key={ct.contract_id} className="border-t border-[var(--border)] align-top">
                      <td className="p-3 font-medium">{ct.contract_no}</td>
                      <td className="p-3">{contractStatus[ct.status] || ct.status}</td>
                      <td className="p-3">{ct.signed_at || '—'}</td>
                      <td className="p-3">
                        {(connectionsByContract[ct.contract_id] || []).length === 0 ? (
                          <span className="text-[var(--muted)]">—</span>
                        ) : (
                          <div className="space-y-2">
                            {(connectionsByContract[ct.contract_id] || []).map((cn) => (
                              <div key={cn.connection_id} className="border border-[var(--border)] rounded-[8px] p-2">
                                <div className="text-xs text-[var(--muted)]">{cn.status}</div>
                                <div className="text-sm">IPv4: {cn.ipv4 || '—'} · VLAN: {cn.vlan_id || '—'}</div>
                              </div>
                            ))}
                          </div>
                        )}
                      </td>
                    </tr>
                  ))}

                  {contracts.length === 0 && (
                    <tr>
                      <td className="p-3 text-[var(--muted)]" colSpan={4}>
                        Договоры пока не созданы.
                      </td>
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
