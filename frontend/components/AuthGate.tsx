'use client'

import { useEffect, useState } from 'react'
import { usePathname, useRouter } from 'next/navigation'
import { getTokens } from '@/lib/api'

const publicRoutes = ['/', '/tariffs', '/connect', '/coverage']

function isPublic(pathname: string | null) {
  if (!pathname) return false
  return publicRoutes.some((route) => pathname === route || pathname.startsWith(`${route}/`))
}

export default function AuthGate({ children }: { children: React.ReactNode }) {
  const pathname = usePathname()
  const router = useRouter()
  const [allowed, setAllowed] = useState(false)

  useEffect(() => {
    if (pathname === '/login' || isPublic(pathname)) {
      setAllowed(true)
      return
    }

    const tokens = getTokens()
    if (!tokens?.access_token) {
      setAllowed(false)
      router.replace('/login')
      return
    }

    setAllowed(true)
  }, [pathname, router])

  if (pathname === '/login' || isPublic(pathname)) return <>{children}</>

  if (!allowed) {
    return (
      <div className="grid min-h-screen place-items-center bg-[var(--bg)] text-sm text-[var(--muted)]">
        <div className="glass-card px-6 py-4 pulse-soft">Открываем систему...</div>
      </div>
    )
  }

  return <>{children}</>
}
