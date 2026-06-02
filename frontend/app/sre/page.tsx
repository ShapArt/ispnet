'use client'
import { useEffect, useState } from 'react'
import LayoutShell from '@/components/LayoutShell'
import SectionHeader from '@/components/SectionHeader'
import DataPanel from '@/components/DataPanel'
import ErrorBanner from '@/components/ErrorBanner'
import { apiFetch } from '@/lib/api'

export default function SrePage() {
  const [runbooks, setRunbooks] = useState<any[]>([])
  const [impact, setImpact] = useState<any[]>([])
  const [kpi, setKpi] = useState<any[]>([])
  const [error, setError] = useState<string | null>(null)
  useEffect(() => { (async () => { try { const [r, i, k] = await Promise.all([apiFetch<any[]>('/api/sre/runbooks'), apiFetch<any[]>('/api/sre/customer-impact'), apiFetch<any[]>('/api/sre/principal-dashboard')]); setRunbooks(r); setImpact(i); setKpi(k) } catch { setError('SRE-раздел доступен после входа и применения SQL-слоя.') } })() }, [])
  return <LayoutShell>
    <SectionHeader eyebrow="SRE" title="Надёжность и регламенты" subtitle="Операционный слой: фоновые задачи, регламенты, влияние на абонентов и доказательства готовности к демонстрации." />
    {error && <ErrorBanner message={error} />}
    <DataPanel title="Стенд ISPNet Rack" badge="99.9% uptime">
      <div className="device-hero product-shadow">
        {['API Gateway', 'PostgreSQL Primary', 'Billing Worker', 'NOC Collector', 'Audit Store'].map((x) => <div key={x} className="device-row"><span><span className="device-led inline-block mr-3" />{x}</span><b>OK</b></div>)}
      </div>
    </DataPanel>
    <div className="grid grid-cols-1 md:grid-cols-4 gap-5 mt-5">{kpi.slice(0,4).map(x=><DataPanel key={x.metric} title={x.metric} badge="kpi"><div className="text-display-lg">{Number(x.value).toLocaleString('ru-RU')}</div></DataPanel>)}</div>
    <DataPanel title="Регламенты реагирования" badge="runbooks"><div className="grid grid-cols-1 xl:grid-cols-2 gap-4">{runbooks.map(x => <div key={x.runbook_code} className="panel-soft"><div className="flex justify-between"><b>{x.runbook_code}</b><span className="badge">{x.severity}</span></div><div className="mt-2 text-tagline">{x.title}</div><p className="text-body text-[var(--muted)] mt-2">Условие запуска: {x.trigger_condition}</p></div>)}</div></DataPanel>
    <DataPanel title="Влияние на абонентов" badge="impact"><div className="table-wrap"><table><thead><tr><th>Узел</th><th>Подключения</th><th>Абоненты</th><th>Открытые заявки</th></tr></thead><tbody>{impact.map((x,i)=><tr key={i}><td>{x.node_name}</td><td>{x.affected_connections}</td><td>{x.affected_customers}</td><td>{x.open_tickets}</td></tr>)}</tbody></table></div></DataPanel>
  </LayoutShell>
}
