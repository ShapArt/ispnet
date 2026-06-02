'use client'

import { useEffect, useMemo, useState } from 'react'
import { useParams } from 'next/navigation'
import Link from 'next/link'
import LayoutShell from '@/components/LayoutShell'
import DataPanel from '@/components/DataPanel'
import ErrorBanner from '@/components/ErrorBanner'
import { apiFetch } from '@/lib/api'

const statusLabel: Record<string, string> = { new: 'новая', in_progress: 'в работе', waiting_customer: 'ждём абонента', resolved: 'решена', closed: 'закрыта' }
const priorityLabel: Record<string, string> = { low: 'низкий', normal: 'обычный', high: 'высокий', critical: 'критический' }
const categoryLabel: Record<string, string> = { connection: 'подключение', billing: 'оплата и счета', outage: 'авария', equipment: 'оборудование', other: 'другое' }
const displaySubject = (subject: string) => subject.replace(/^Демо обращение/i, 'Обращение')

export default function TicketDetailsPage() {
  const params = useParams<{ id: string }>()
  const id = useMemo(() => params?.id, [params])
  const [ticket, setTicket] = useState<any>(null)
  const [comments, setComments] = useState<any[]>([])
  const [newComment, setNewComment] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [message, setMessage] = useState<string | null>(null)

  async function load() {
    if (!id) return
    setError(null)
    const t = await apiFetch(`/api/tickets/${id}`)
    const c = await apiFetch<any[]>(`/api/tickets/${id}/comments`)
    setTicket(t); setComments(c)
  }
  useEffect(() => { load().catch((e:any) => setError(e?.message || 'Не удалось загрузить заявку')) }, [id])

  return <LayoutShell>
    <div className="mb-4 text-caption text-[var(--muted)]"><Link href="/tickets" className="text-link">Обращения</Link> / карточка</div>
    <div className="topbar">
      <div><h1 className="text-display-lg">{ticket ? displaySubject(ticket.subject) : 'Обращение'}</h1>{ticket && <p className="text-body text-[var(--muted)]">Статус: {statusLabel[ticket.status] || ticket.status} · Приоритет: {priorityLabel[ticket.priority] || ticket.priority}</p>}</div>
      {ticket && <div className="flex flex-wrap gap-2"><select value={ticket.status} onChange={(e)=>setTicket({...ticket, status:e.target.value})} className="input max-w-[240px]">{Object.keys(statusLabel).map((s)=><option key={s} value={s}>{statusLabel[s]}</option>)}</select><button className="btn" onClick={async()=>{try{setError(null); setMessage(null); await apiFetch(`/api/tickets/${ticket.ticket_id}`, {method:'PATCH', body:JSON.stringify({status:ticket.status})}); setMessage('Статус обновлён'); await load()}catch(e:any){setError(e?.message || 'Не удалось обновить статус')}}}>Сохранить</button></div>}
    </div>
    {error && <ErrorBanner message={error} />}{message && <div className="mb-4 rounded-[8px] border border-[rgba(11,122,69,.2)] bg-white p-4 text-sm text-[var(--ok)]">{message}</div>}
    {ticket && <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
      <DataPanel title="Детали" badge={categoryLabel[ticket.category] || ticket.category}><div className="space-y-3 text-body"><div><span className="text-[var(--muted)]">Канал:</span> {ticket.channel}</div><div><span className="text-[var(--muted)]">Открыта:</span> {new Date(ticket.opened_at).toLocaleString('ru-RU')}</div><div><span className="text-[var(--muted)]">SLA:</span> {ticket.sla_minutes} минут</div><div><span className="text-[var(--muted)]">Описание:</span><div className="mt-1">{ticket.description || '—'}</div></div></div></DataPanel>
      <div className="lg:col-span-2"><DataPanel title="Хронология" badge={`${comments.length} комментариев`}><div className="space-y-3">{comments.map((c)=><div key={c.comment_id} className="panel-soft"><div className="text-caption text-[var(--muted)]">{new Date(c.created_at).toLocaleString('ru-RU')}</div><div className="text-body mt-1">{c.body}</div></div>)}{comments.length===0 && <div className="text-body text-[var(--muted)]">Комментариев пока нет</div>}<div className="pt-3"><textarea value={newComment} onChange={(e)=>setNewComment(e.target.value)} className="min-h-[100px]" placeholder="Комментарий к обращению" /><button className="btn mt-3" disabled={!newComment.trim()} onClick={async()=>{try{await apiFetch(`/api/tickets/${ticket.ticket_id}/comments`, {method:'POST', body:JSON.stringify({body:newComment})}); setNewComment(''); await load()}catch(e:any){setError(e?.message || 'Не удалось добавить комментарий')}}}>Опубликовать</button></div></div></DataPanel></div>
    </div>}
  </LayoutShell>
}
