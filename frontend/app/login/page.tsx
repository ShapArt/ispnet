'use client'

import { useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { API_BASE, setTokens } from '@/lib/api'
import ErrorBanner from '@/components/ErrorBanner'

async function readError(res: Response) {
  const text = await res.text()
  try {
    const data = JSON.parse(text)
    if (typeof data.detail === 'string') return data.detail
    return JSON.stringify(data)
  } catch {
    return text || `HTTP ${res.status}`
  }
}

export default function LoginPage() {
  const router = useRouter()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function login() {
    setLoading(true)
    setError(null)
    try {
      const res = await fetch(`${API_BASE}/api/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json; charset=utf-8', Accept: 'application/json' },
        body: JSON.stringify({ email, password }),
      })
      if (!res.ok) throw new Error(await readError(res))
      const data = await res.json()
      setTokens({ access_token: data.access_token, refresh_token: data.refresh_token })
      router.push(email === 'ivanov@isp.local' ? '/portal' : '/dashboard')
    } catch (e: any) {
      setError(e?.message || 'Не удалось войти. Проверь backend, базу и учётные данные.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="relative grid min-h-screen place-items-center overflow-hidden bg-[var(--canvas-parchment)] px-5 py-10">
      <div className="relative z-10 grid w-full max-w-[1120px] gap-6 lg:grid-cols-[.95fr_1.05fr]">
        <section className="rounded-[28px] bg-white p-8 md:p-10">
          <Link href="/" className="text-link">← Публичный сайт</Link>
          <div className="badge mt-8">внутренняя система</div>
          <h1 className="mt-4 text-5xl font-semibold tracking-[0px]">Вход в ISPNet Control</h1>
          <p className="mt-4 text-lg text-[var(--muted-strong)]">
            Доступ к CRM, счетам, обращениям, сетевым узлам, аудиту и личному кабинету зависит от роли пользователя.
          </p>
          <div className="mt-8 grid gap-3 text-sm text-[var(--muted-strong)]">
            <div className="rounded-[8px] border border-[var(--hairline)] bg-[var(--canvas-parchment)] p-4">
              <b>Разделы после входа</b>
              <div className="mt-2">CRM, обращения, счета, NOC, отчёты, аудит и личный кабинет абонента.</div>
            </div>
            <div className="rounded-[8px] border border-[var(--hairline)] bg-[var(--canvas-parchment)] p-4">
              <b>Проверка доступа</b>
              <div className="mt-2">Каждая роль видит только свои разделы, а действия фиксируются в журнале аудита.</div>
            </div>
          </div>
        </section>

        <section className="rounded-[28px] bg-white p-8 md:p-10">
          <div className="text-2xl font-semibold">Авторизация</div>
          <div className="mt-2 text-[var(--muted)]">Введите учётные данные пользователя</div>

          <div className="mt-7 grid gap-4">
            <label className="grid gap-2 text-sm text-[var(--muted-strong)]">
              Логин
              <input className="input" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="email" />
            </label>
            <label className="grid gap-2 text-sm text-[var(--muted-strong)]">
              Пароль
              <input className="input" type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="password" />
            </label>
            {error && <ErrorBanner message={error} />}
            <button disabled={loading} className="btn w-full disabled:cursor-not-allowed disabled:opacity-60" onClick={() => void login()}>
              {loading ? 'Входим...' : 'Войти'}
            </button>
          </div>
        </section>
      </div>
    </main>
  )
}
