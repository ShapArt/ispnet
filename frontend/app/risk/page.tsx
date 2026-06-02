'use client'
import { useEffect, useState } from 'react'
import LayoutShell from '@/components/LayoutShell'
import SectionHeader from '@/components/SectionHeader'
import DataPanel from '@/components/DataPanel'
import ErrorBanner from '@/components/ErrorBanner'
import { apiFetch } from '@/lib/api'

export default function RiskPage() {
  const [matrix, setMatrix] = useState<any[]>([])
  const [controls, setControls] = useState<any[]>([])
  const [error, setError] = useState<string | null>(null)
  useEffect(() => { (async () => {
    try {
      const [m, c] = await Promise.all([apiFetch<any[]>('/api/risk/matrix'), apiFetch<any[]>('/api/risk/controls')])
      setMatrix(m); setControls(c)
    } catch { setError('Риск-реестр доступен администратору или инженеру после применения SQL-слоя.') }
  })() }, [])
  const critical = matrix.filter(x => ['high','critical'].includes(x.impact)).length
  return <LayoutShell>
    <SectionHeader eyebrow="Риски безопасности" title="Реестр рисков и контролей" subtitle="Каждый риск БД и приложения связан с конкретным артефактом: SQL, backend-зависимостью, аудитом, тестом или документом." />
    {error && <ErrorBanner message={error} />}
    <div className="grid grid-cols-1 md:grid-cols-3 gap-5 mt-6">
      <DataPanel title="Риски" badge="реестр"><div className="text-4xl font-semibold">{new Set(matrix.map(x=>x.risk_code)).size}</div></DataPanel>
      <DataPanel title="Высокие/критические" badge="внимание"><div className="text-4xl font-semibold">{critical}</div></DataPanel>
      <DataPanel title="Контроли" badge="ASVS/SSDF"><div className="text-4xl font-semibold">{controls.length}</div></DataPanel>
    </div>
    <DataPanel title="Матрица риск-контроль" badge="доказательства"><div className="overflow-auto"><table className="w-full text-sm"><thead className="text-[var(--muted)]"><tr><th className="text-left py-2">Риск</th><th className="text-left">Актив</th><th className="text-left">Влияние</th><th className="text-left">Вероятность</th><th className="text-left">Контроль</th><th className="text-left">Доказательство</th></tr></thead><tbody>{matrix.map((x,i)=><tr key={i} className="border-t border-[var(--border)]"><td className="py-2"><b>{x.risk_code}</b><div className="text-xs text-[var(--muted)]">{x.risk_title}</div></td><td>{x.asset}</td><td><span className="badge">{x.impact}</span></td><td>{x.likelihood}</td><td>{x.control_code}</td><td className="font-mono text-xs text-[var(--muted)]">{x.evidence_location}</td></tr>)}</tbody></table></div></DataPanel>
  </LayoutShell>
}
