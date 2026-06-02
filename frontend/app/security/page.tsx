'use client'
import { useEffect, useState } from 'react'
import LayoutShell from '@/components/LayoutShell'
import SectionHeader from '@/components/SectionHeader'
import DataPanel from '@/components/DataPanel'
import ErrorBanner from '@/components/ErrorBanner'
import { apiFetch } from '@/lib/api'

const sqlInjectionChecks = [
  "POST /api/auth/login: payload ' OR '1'='1 не проходит авторизацию",
  "GET /api/customers?q=...: поиск выполняется через SQLAlchemy bind-параметры",
  "POST /api/public/leads: поля заявки сохраняются как данные, SQL-команды из строки не исполняются",
]

const dbProtection = [
  'валидация входных данных через Pydantic-схемы',
  'параметризованные запросы SQLAlchemy text(..., params)',
  'разграничение доступа по ролям admin/operator/engineer/customer',
  'журналирование изменений в audit.audit_log',
  'первичные и внешние ключи PostgreSQL для связности данных',
]

export default function SecurityPage() {
  const [perms, setPerms] = useState<any[]>([])
  const [posture, setPosture] = useState<any[]>([])
  const [naming, setNaming] = useState<any[]>([])
  const [error, setError] = useState<string | null>(null)
  useEffect(() => { ;(async () => {
    try {
      const [p, s, n] = await Promise.all([
        apiFetch<any[]>('/api/security/permissions'),
        apiFetch<any[]>('/api/security/posture'),
        apiFetch<any[]>('/api/security/naming-audit'),
      ])
      setPerms(p || []); setPosture(s || []); setNaming(n || [])
    } catch { setError('Раздел безопасности доступен admin/engineer. Проверь роль и применённые SQL-скрипты.') }
  })() }, [])
  return <LayoutShell>
    <div className="topbar"><SectionHeader eyebrow="Контур безопасности" title="Защита базы данных и доступа" subtitle="Пользовательский ввод проходит валидацию, SQL выполняется через параметры, доступ к разделам ограничен ролями." /></div>
    {error && <ErrorBanner message={error} />}
    <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
      <DataPanel title="Защита от SQL-инъекций" badge="проверено">
        <div className="space-y-3 text-sm">
          {sqlInjectionChecks.map((x) => <div key={x} className="panel-soft p-3">{x}</div>)}
        </div>
      </DataPanel>
      <DataPanel title="Механизмы защиты БД" badge="PostgreSQL">
        <div className="space-y-3 text-sm">
          {dbProtection.map((x) => <div key={x} className="flex gap-3 border-b border-white/10 pb-2"><b>•</b><span>{x}</span></div>)}
        </div>
      </DataPanel>
      <DataPanel title="Профиль безопасности" badge="SQL view"><div className="space-y-3">{posture.map(x => <div key={x.metric} className="flex justify-between border-b border-white/10 pb-2"><span className="text-[var(--muted)]">{x.metric}</span><b>{x.value}</b></div>)}</div></DataPanel>
      <DataPanel title="Роли и разрешения" badge="минимум прав"><div className="space-y-2 text-sm">{Array.from(new Set(perms.map(p => p.role_code))).map(role => <div key={String(role)} className="panel-soft p-3"><b>{String(role)}</b><div className="mt-1 text-xs text-[var(--muted)]">{perms.filter(p => p.role_code===role).length} разрешений</div></div>)}</div></DataPanel>
    </div>
    <div className="mt-5"><DataPanel title="Таблицы и структура БД" badge="целостность">
      <div className="space-y-3">{naming.map(x => <div key={x.table_name} className="flex justify-between border-b border-white/10 pb-2"><span>{x.table_schema}.{x.table_name}</span><span className="badge">{x.naming_status}</span></div>)}</div>
    </DataPanel></div>
    <div className="mt-5"><DataPanel title="Матрица разрешений" badge="RBAC">
      <div className="table-wrap"><table><thead><tr><th>Роль</th><th>Разрешение</th><th>Описание</th></tr></thead><tbody>{perms.map((p, idx) => <tr key={idx}><td>{p.role_code}</td><td>{p.permission_code}</td><td>{p.description || '—'}</td></tr>)}</tbody></table></div>
    </DataPanel></div>
  </LayoutShell>
}
