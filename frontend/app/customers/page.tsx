'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import EmptyState from '@/components/EmptyState'
import ErrorBanner from '@/components/ErrorBanner'
import LayoutShell from '@/components/LayoutShell'
import DataPanel from '@/components/DataPanel'
import SectionHeader from '@/components/SectionHeader'
import { TableSkeletonRows } from '@/components/LoadingSkeleton'
import { apiFetch } from '@/lib/api'

type Customer = { customer_id: string; full_name: string; customer_type: string; phone?: string; email?: string; address?: string }
const typeLabels: Record<string, string> = { individual: 'физлицо', business: 'юрлицо' }

export default function CustomersPage() {
  const [items, setItems] = useState<Customer[]>([])
  const [q, setQ] = useState('')
  const [name, setName] = useState('Смирнов Алексей Павлович')
  const [phone, setPhone] = useState('+7-916-240-18-33')
  const [email, setEmail] = useState('smirnov.ap@ispnet-demo.ru')
  const [address, setAddress] = useState('Москва, Ленинградский проспект, д. 35')
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function load() {
    setLoading(true); setError(null)
    try { const data = await apiFetch<any>(`/api/customers?limit=120${q ? `&q=${encodeURIComponent(q)}` : ''}`); setItems(data.items || []) }
    catch (e: any) { setError(e?.message || 'Не удалось загрузить абонентов. Проверь токен, backend и seed базы данных.') }
    finally { setLoading(false) }
  }
  useEffect(() => { void load() }, [])

  async function createCustomer() {
    setSaving(true); setError(null)
    try {
      await apiFetch('/api/customers', { method: 'POST', body: JSON.stringify({ customer_type: 'individual', full_name: name.trim(), phone: phone.trim(), email: email.trim(), address: address.trim() }) })
      setName(''); setPhone(''); setEmail(`new.${Date.now()}@ispnet-demo.ru`); setAddress('')
      await load()
    } catch (e: any) { setError(e?.message || 'Не удалось создать абонента. Проверь уникальность телефона/email и заполненность ФИО.') }
    finally { setSaving(false) }
  }

  return <LayoutShell>
    <SectionHeader eyebrow="CRM" title="Абоненты" subtitle="Карточки физических и юридических лиц: поиск, добавление, просмотр договоров и связанного биллинга." />
    <section className="grid gap-5 xl:grid-cols-[1fr_380px]">
      <DataPanel title="Реестр абонентов" badge={`${items.length} строк`}>
        <div className="mb-4 flex flex-wrap gap-2"><input value={q} onChange={(e)=>setQ(e.target.value)} placeholder="ФИО, телефон, email" className="input max-w-[420px]" /><button className="btn-secondary" onClick={() => void load()}>Найти</button></div>
        {error && <ErrorBanner message={error} />}
        {loading ? <TableSkeletonRows rows={8} columns={5} /> : items.length ? <div className="table-wrap"><table><thead><tr><th>Абонент</th><th>Тип</th><th>Телефон</th><th>Эл. почта</th><th>Карточка</th></tr></thead><tbody>{items.map((c)=><tr key={c.customer_id}><td><b>{c.full_name}</b><div className="text-xs text-[var(--muted)]">{c.address || 'адрес не указан'}</div></td><td>{typeLabels[c.customer_type] || c.customer_type}</td><td>{c.phone || '-'}</td><td>{c.email || '-'}</td><td><Link className="text-link" href={`/customers/${c.customer_id}`}>открыть →</Link></td></tr>)}</tbody></table></div> : <EmptyState title="Абоненты не найдены" detail="Измени поиск или примени массовый seed." />}
      </DataPanel>
      <DataPanel title="Добавить абонента" badge="оператор">
        <div className="grid gap-3"><input className="input" placeholder="ФИО" value={name} onChange={(e)=>setName(e.target.value)} /><input className="input" placeholder="Телефон" value={phone} onChange={(e)=>setPhone(e.target.value)} /><input className="input" placeholder="Email" value={email} onChange={(e)=>setEmail(e.target.value)} /><input className="input" placeholder="Адрес подключения" value={address} onChange={(e)=>setAddress(e.target.value)} /><button disabled={saving || !name.trim()} className="btn disabled:opacity-50" onClick={() => void createCustomer()}>{saving ? 'Сохраняем...' : 'Создать абонента'}</button><p className="text-caption text-[var(--muted)]">Если не создаётся — внизу будет точная ошибка backend, а не молчаливый фейл.</p></div>
      </DataPanel>
    </section>
  </LayoutShell>
}
