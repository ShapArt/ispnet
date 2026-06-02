'use client'

import { useEffect, useMemo, useState } from 'react'
import { useParams } from 'next/navigation'
import Link from 'next/link'
import LayoutShell from '@/components/LayoutShell'
import { apiFetch } from '@/lib/api'

const invoiceStatus: Record<string, string> = {
  issued: 'выставлен',
  overdue: 'просрочен',
  paid: 'оплачен',
  canceled: 'отменён',
}

export default function InvoiceDetailsPage() {
  const params = useParams<{ id: string }>()
  const id = useMemo(() => params?.id, [params])

  const [invoice, setInvoice] = useState<any>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!id) return
    ;(async () => {
      setError(null)
      try {
        const inv = await apiFetch(`/api/billing/invoices/${id}`)
        setInvoice(inv)
      } catch {
        setError('Не удалось загрузить счёт')
      }
    })()
  }, [id])

  return (
    <LayoutShell>
      <div className="text-sm text-[var(--muted)]">
        <Link href="/billing" className="hover:underline">Биллинг</Link> / счёт
      </div>

      <div className="flex items-center justify-between gap-4 flex-wrap mt-2">
        <div>
          <h1 className="text-[34px] font-semibold leading-[1.1] tracking-[0px]">Счёт</h1>
          <div className="text-sm text-[var(--muted)] mt-1">{invoice ? `Статус: ${invoiceStatus[invoice.status] || invoice.status} · Итого: ${Number(invoice.total_amount).toLocaleString('ru-RU')} ₽` : ''}</div>
        </div>
      </div>

      {error && <div className="mt-4 text-[var(--danger)]">{error}</div>}

      {invoice && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 mt-6">
          <div className="lg:col-span-1 border border-[var(--border)] bg-[var(--panel)] rounded-[10px] p-4">
            <div className="text-sm text-[var(--muted)]">Параметры</div>
            <div className="mt-3 space-y-2 text-sm">
              <div><span className="text-[var(--muted)]">Период:</span> {invoice.period_start} → {invoice.period_end}</div>
              <div><span className="text-[var(--muted)]">Срок оплаты:</span> {invoice.due_at}</div>
              <div><span className="text-[var(--muted)]">Выставлен:</span> {invoice.issued_at}</div>
              <div><span className="text-[var(--muted)]">Лицевой счёт:</span> {invoice.account_id}</div>
            </div>
          </div>

          <div className="lg:col-span-2 border border-[var(--border)] bg-[var(--panel)] rounded-[10px] overflow-hidden">
            <div className="px-4 py-3 border-b border-[var(--border)] text-sm text-[var(--muted)]">Позиции</div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="text-[var(--muted)]">
                  <tr>
                    <th className="text-left p-3">Тип</th>
                    <th className="text-left p-3">Описание</th>
                    <th className="text-left p-3">Кол-во</th>
                    <th className="text-left p-3">Сумма</th>
                  </tr>
                </thead>
                <tbody>
                  {(invoice.items || []).map((it: any) => (
                    <tr key={it.invoice_item_id} className="border-t border-[var(--border)]">
                      <td className="p-3">{it.item_type}</td>
                      <td className="p-3">{it.description}</td>
                      <td className="p-3">{it.qty}</td>
                      <td className="p-3">{Number(it.amount).toLocaleString('ru-RU')} ₽</td>
                    </tr>
                  ))}
                  {(invoice.items || []).length === 0 && (
                    <tr>
                      <td className="p-3 text-[var(--muted)]" colSpan={4}>Позиции не найдены</td>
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
