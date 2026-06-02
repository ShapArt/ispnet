'use client'
import { useEffect, useState } from 'react'
import LayoutShell from '@/components/LayoutShell'
import SectionHeader from '@/components/SectionHeader'
import DataPanel from '@/components/DataPanel'
import ErrorBanner from '@/components/ErrorBanner'
import { apiFetch } from '@/lib/api'

export default function QualityPage() {
  const [readiness, setReadiness] = useState<any[]>([])
  const [gates, setGates] = useState<any[]>([])
  const [error, setError] = useState<string | null>(null)
  useEffect(() => { (async () => {
    try {
      const [r, g] = await Promise.all([apiFetch<any[]>('/api/quality/release-readiness'), apiFetch<any[]>('/api/quality/gates')])
      setReadiness(r); setGates(g)
    } catch { setError('Раздел качества доступен администратору или инженеру после применения SQL-слоя.') }
  })() }, [])
  return <LayoutShell>
    <SectionHeader eyebrow="Контроль качества" title="Гейты релиза и готовность к защите" subtitle="Видимая система качества: валидация БД, контрактные тесты backend, сборка frontend, трассировка безопасности и готовность РПЗ." />
    {error && <ErrorBanner message={error} />}
    <div className="grid grid-cols-1 xl:grid-cols-3 gap-5 mt-6">{readiness.map(x => <DataPanel key={x.layer} title={x.layer} badge={x.readiness}><div className="text-3xl font-semibold">{x.passed_gates}/{x.total_gates}</div><p className="text-sm text-[var(--muted)] mt-2">ошибок: {x.failed_gates} · предупреждений: {x.warning_gates} · не запускалось: {x.not_run_gates}</p></DataPanel>)}</div>
    <DataPanel title="Гейты качества" badge="контракт CI"><div className="overflow-auto"><table className="w-full text-sm"><thead className="text-[var(--muted)]"><tr><th className="text-left py-2">Гейт</th><th className="text-left">Слой</th><th className="text-left">Команда</th><th className="text-left">Статус</th><th className="text-left">Доказательство</th></tr></thead><tbody>{gates.map((x,i)=><tr key={i} className="border-t border-[var(--border)]"><td className="py-2"><b>{x.gate_code}</b><div className="text-xs text-[var(--muted)]">{x.gate_name}</div></td><td>{x.layer}</td><td className="font-mono text-xs">{x.command}</td><td><span className="badge">{x.status}</span></td><td className="text-xs text-[var(--muted)]">{x.evidence_path}</td></tr>)}</tbody></table></div></DataPanel>
  </LayoutShell>
}
