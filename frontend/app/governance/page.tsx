'use client'
import { useEffect, useState } from 'react'
import LayoutShell from '@/components/LayoutShell'
import SectionHeader from '@/components/SectionHeader'
import DataPanel from '@/components/DataPanel'
import ErrorBanner from '@/components/ErrorBanner'
import { apiFetch } from '@/lib/api'

export default function GovernancePage() {
  const [catalog, setCatalog] = useState<any[]>([])
  const [pd, setPd] = useState<any[]>([])
  const [naming, setNaming] = useState<any[]>([])
  const [error, setError] = useState<string | null>(null)
  useEffect(() => { (async () => {
    try {
      const [c, p, n] = await Promise.all([
        apiFetch<any[]>('/api/governance/data-catalog'),
        apiFetch<any[]>('/api/governance/personal-data-map'),
        apiFetch<any[]>('/api/governance/naming-audit'),
      ])
      setCatalog(c); setPd(p); setNaming(n)
    } catch { setError('Раздел управления данными доступен администратору или инженеру после применения SQL-слоя.') }
  })() }, [])
  return <LayoutShell>
    <SectionHeader eyebrow="Управление данными" title="Каталог данных, хранение и аудит именования" subtitle="Наглядный слой для курсовой: владельцы данных, классификация, сроки хранения и правила именования." />
    {error && <ErrorBanner message={error} />}
    <div className="grid grid-cols-1 xl:grid-cols-3 gap-5 mt-6">
      <DataPanel title="Объекты данных" badge="каталог"><div className="text-4xl font-semibold">{catalog.length}</div><p className="text-[var(--muted)] mt-2 text-sm">таблицы и представления с бизнес-владельцами</p></DataPanel>
      <DataPanel title="Персональные данные" badge="privacy"><div className="text-4xl font-semibold">{pd.length}</div><p className="text-[var(--muted)] mt-2 text-sm">колонки, где нужны маскирование или ограниченный доступ</p></DataPanel>
      <DataPanel title="Именование" badge="DBNS"><div className="space-y-2">{naming.slice(0, 6).map((x, i) => <div key={i} className="flex justify-between text-sm"><span>{x.table_schema}.{x.table_name}</span><span className="badge">{x.table_naming_status}</span></div>)}</div></DataPanel>
    </div>
    <DataPanel title="Каталог данных" badge="governance.v_data_catalog"><div className="overflow-auto"><table className="w-full text-sm"><thead className="text-[var(--muted)]"><tr><th className="text-left py-2">Объект</th><th className="text-left">Владелец</th><th className="text-left">Термин</th><th className="text-left">Класс</th><th className="text-left">Хранение</th></tr></thead><tbody>{catalog.map((x,i)=><tr key={i} className="border-t border-[var(--border)]"><td className="py-2 font-mono text-xs">{x.schema_name}.{x.object_name}</td><td>{x.owner_role}</td><td>{x.business_term}</td><td><span className="badge">{x.classification}</span></td><td>{x.policy_code || '—'}</td></tr>)}</tbody></table></div></DataPanel>
    <DataPanel title="Карта персональных данных" badge="маскирование"><div className="overflow-auto"><table className="w-full text-sm"><thead className="text-[var(--muted)]"><tr><th className="text-left py-2">Объект</th><th className="text-left">Колонка</th><th className="text-left">Класс</th><th className="text-left">Маскирование</th><th className="text-left">Смысл</th></tr></thead><tbody>{pd.map((x,i)=><tr key={i} className="border-t border-[var(--border)]"><td className="py-2 font-mono text-xs">{x.schema_name}.{x.object_name}</td><td className="font-mono text-xs">{x.column_name}</td><td>{x.classification}</td><td>{x.masking_rule}</td><td className="text-[var(--muted)]">{x.description}</td></tr>)}</tbody></table></div></DataPanel>
  </LayoutShell>
}
