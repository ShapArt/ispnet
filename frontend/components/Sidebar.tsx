'use client'

import Link from 'next/link'
import { useEffect, useMemo, useState } from 'react'
import { usePathname, useRouter } from 'next/navigation'
import { API_BASE, clearTokens, getTokens } from '@/lib/api'

type Me = { email: string; full_name?: string; roles?: string[] }

type NavItem = {
  href: string
  label: string
  roles: string[]
}

const workspaceNav: NavItem[] = [
  { href: '/dashboard', label: 'Центр', roles: ['admin', 'operator', 'engineer'] },
  { href: '/customers', label: 'Абоненты', roles: ['admin', 'operator'] },
  { href: '/tickets', label: 'Обращения', roles: ['admin', 'operator', 'engineer'] },
  { href: '/billing', label: 'Биллинг', roles: ['admin', 'operator'] },
  { href: '/noc', label: 'NOC', roles: ['admin', 'operator', 'engineer'] },
  { href: '/topology', label: 'Топология', roles: ['admin', 'operator', 'engineer'] },
  { href: '/provisioning', label: 'Подключения', roles: ['admin', 'operator', 'engineer'] },
  { href: '/reports', label: 'Отчёты', roles: ['admin', 'operator', 'engineer'] },
  { href: '/security', label: 'Защита', roles: ['admin'] },
]

const customerNav: NavItem[] = [
  { href: '/portal', label: 'Личный кабинет', roles: ['customer'] },
]

function canSee(item: NavItem, roles: string[]) {
  return item.roles.some((r) => roles.includes(r))
}

export default function Sidebar() {
  const path = usePathname()
  const router = useRouter()
  const [me, setMe] = useState<Me | null>(null)

  useEffect(() => {
    const tokens = getTokens()
    if (!tokens?.access_token) {
      setMe(null)
      return
    }

    let alive = true
    fetch(`${API_BASE}/api/auth/me`, {
      headers: { Authorization: `Bearer ${tokens.access_token}`, Accept: 'application/json' },
    })
      .then(async (res) => {
        if (!res.ok) throw new Error(String(res.status))
        return res.json()
      })
      .then((data) => { if (alive) setMe(data) })
      .catch(() => {
        clearTokens()
        if (alive) setMe(null)
      })

    return () => { alive = false }
  }, [path])

  const roles = me?.roles || []
  const isCustomerOnly = roles.includes('customer') && !roles.some((r) => ['admin', 'operator', 'engineer'].includes(r))

  useEffect(() => {
    if (!isCustomerOnly) return
    if (path && !path.startsWith('/portal') && !['/', '/tariffs', '/coverage', '/connect', '/login'].includes(path)) {
      router.replace('/portal')
    }
  }, [isCustomerOnly, path, router])

  const nav = useMemo(() => {
    if (!me) return []
    if (isCustomerOnly) return customerNav
    return workspaceNav.filter((item) => canSee(item, roles))
  }, [me, isCustomerOnly, roles])

  return (
    <header className="sidebar">
      <div className="app-nav-primary">
        <Link href="/" className="app-brand">ISPNet Control</Link>
        <Link href="/tariffs" className="hide-mobile">Тарифы</Link>
        <Link href="/connect" className="hide-mobile">Подключение</Link>
        <Link href="/coverage" className="hide-mobile">Покрытие</Link>
        {me && <span className="nav-user-pill hide-mobile">{roles.join(' / ') || 'роль не определена'}</span>}
        <button
          type="button"
          className="btn-dark-utility"
          onClick={() => {
            clearTokens()
            router.push('/login')
          }}
        >
          {me ? 'Выйти' : 'Войти'}
        </button>
      </div>
      <nav className="app-nav-sub" aria-label="Разделы системы">
        <span className="sub-nav-category">{isCustomerOnly ? 'Личный кабинет' : 'Разделы системы'}</span>
        {nav.map((item) => {
          const active = path === item.href || path?.startsWith(`${item.href}/`)
          return <Link key={item.href} href={item.href} className={`nav-chip ${active ? 'nav-chip-active' : ''}`}>{item.label}</Link>
        })}
        {isCustomerOnly && <span className="nav-chip nav-chip-muted">служебные разделы скрыты по RBAC</span>}
      </nav>
    </header>
  )
}
