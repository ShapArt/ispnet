'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import EmptyState from '@/components/EmptyState'
import ErrorBanner from '@/components/ErrorBanner'
import LayoutShell from '@/components/LayoutShell'
import DataPanel from '@/components/DataPanel'
import { TableSkeletonRows } from '@/components/LoadingSkeleton'
import { apiFetch } from '@/lib/api'

type Ticket = {
  ticket_id: string
  subject: string
  status: string
  priority: string
  category: string
  opened_at?: string
  created_at: string
}

const statusLabels: Record<string, string> = {
  new: 'новая',
  in_progress: 'в работе',
  waiting_customer: 'ждет абонента',
  resolved: 'решена',
  closed: 'закрыта',
}

const priorityLabels: Record<string, string> = {
  low: 'низкий',
  normal: 'обычный',
  high: 'высокий',
  critical: 'критичный',
}

const categoryLabels: Record<string, string> = {
  connection: 'подключение',
  billing: 'оплата и счета',
  outage: 'авария',
  equipment: 'оборудование',
  other: 'прочее',
}

function displaySubject(subject: string) {
  return subject.replace(/^Демо обращение/i, 'Обращение')
}

export default function TicketsPage() {
  const [items, setItems] = useState<Ticket[]>([])
  const [status, setStatus] = useState('')
  const [subject, setSubject] = useState('')
  const [description, setDescription] = useState('')
  const [category, setCategory] = useState('connection')
  const [priority, setPriority] = useState('normal')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  async function load() {
    setLoading(true)
    setError(null)
    try {
      const data = await apiFetch<any>(`/api/tickets?limit=80${status ? `&status=${status}` : ''}`)
      setItems(data.items || [])
    } catch {
      setError('Не удалось загрузить заявки. Проверь backend и роль пользователя.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { void load() }, [])

  async function createTicket() {
    setError(null)
    try {
      await apiFetch('/api/tickets', {
        method: 'POST',
        body: JSON.stringify({
          category,
          priority,
          subject,
          description,
        }),
      })
      setSubject('')
      setDescription('')
      await load()
    } catch {
      setError('Не удалось создать заявку. Проверь права operator/admin и заполненность темы.')
    }
  }

  return (
    <LayoutShell>
      <div className="topbar">
        <div>
          <div className="text-sm text-[var(--muted)]">Поддержка / SLA / инциденты</div>
          <h1 className="text-2xl font-bold">Заявки и инциденты</h1>
        </div>
      </div>
      <section className="grid gap-5 xl:grid-cols-[1fr_360px]">
        <DataPanel title="Очередь обращений" badge={`${items.length} строк`}>
          <div className="mb-4 flex flex-wrap gap-2">
            <select className="input max-w-[220px]" value={status} onChange={(e) => setStatus(e.target.value)}>
              <option value="">Все статусы</option>
              <option value="new">новая</option>
              <option value="in_progress">в работе</option>
              <option value="waiting_customer">ждет абонента</option>
              <option value="resolved">решена</option>
            </select>
            <button className="btn btn-secondary" onClick={() => void load()}>Применить</button>
          </div>
          {error && <ErrorBanner message={error} />}
          {loading ? (
            <TableSkeletonRows rows={8} columns={5} />
          ) : items.length ? (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Тема</th>
                    <th>Категория</th>
                    <th>Приоритет</th>
                    <th>Статус</th>
                    <th>Карточка</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((ticket) => (
                    <tr key={ticket.ticket_id}>
                      <td>
                        <b>{displaySubject(ticket.subject)}</b>
                        <div className="text-xs text-[var(--muted)]">
                          {new Date(ticket.opened_at || ticket.created_at).toLocaleString('ru-RU')}
                        </div>
                      </td>
                      <td>{categoryLabels[ticket.category] || ticket.category}</td>
                      <td>{priorityLabels[ticket.priority] || ticket.priority}</td>
                      <td>{statusLabels[ticket.status] || ticket.status}</td>
                      <td><Link className="text-link" href={`/tickets/${ticket.ticket_id}`}>открыть →</Link></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <EmptyState title="Заявок нет" detail="Создай заявку или примени массовый seed." />
          )}
        </DataPanel>
        <DataPanel title="Новая заявка" badge="поддержка">
          <div className="grid gap-3">
            <input className="input" placeholder="Тема обращения" value={subject} onChange={(e) => setSubject(e.target.value)} />
            <select className="input" value={category} onChange={(e) => setCategory(e.target.value)}>
              <option value="connection">подключение</option>
              <option value="billing">оплата и счета</option>
              <option value="outage">авария</option>
              <option value="equipment">оборудование</option>
              <option value="other">прочее</option>
            </select>
            <select className="input" value={priority} onChange={(e) => setPriority(e.target.value)}>
              <option value="low">низкий</option>
              <option value="normal">обычный</option>
              <option value="high">высокий</option>
              <option value="critical">критичный</option>
            </select>
            <textarea
              className="input min-h-[120px] resize-y"
              placeholder="Описание обращения: что произошло, адрес, удобное время связи"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
            <button className="btn" disabled={!subject || !description} onClick={() => void createTicket()}>Создать обращение</button>
          </div>
        </DataPanel>
      </section>
    </LayoutShell>
  )
}
