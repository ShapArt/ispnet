'use client'

import { API_BASE } from '@/lib/api'
import { PublicFooter, PublicNav } from '@/components/PublicChrome'
import Link from 'next/link'
import { useEffect, useState } from 'react'

const tariffOptions = [
  ['HOME_300', 'Дом 300 — 300 Мбит/с — 490 ₽/мес.'],
  ['HOME_700', 'Дом 700 — 700 Мбит/с — 690 ₽/мес.'],
  ['PRO_1000', 'PRO 1000 — 1 Гбит/с — 890 ₽/мес.'],
  ['SMB_STATIC', 'SMB Static — 500 Мбит/с — 1490 ₽/мес.'],
]

const steps = [
  ['01', 'Заявка', 'Клиент оставляет контакты и адрес подключения.'],
  ['02', 'Проверка', 'Оператор сверяет адрес с зоной покрытия и тарифом.'],
  ['03', 'Монтаж', 'Инженер резервирует порт и фиксирует подключение.'],
  ['04', 'Биллинг', 'Система создаёт договор, счёт и историю аудита.'],
]

export default function ConnectPage() {
  const [fullName, setFullName] = useState('')
  const [phone, setPhone] = useState('')
  const [address, setAddress] = useState('')
  const [tariffCode, setTariffCode] = useState('HOME_700')
  const [status, setStatus] = useState<string | null>(null)

  useEffect(() => {
    const code = new URLSearchParams(window.location.search).get('tariff')
    if (code) setTariffCode(code)
  }, [])

  async function submit() {
    setStatus('Отправляем заявку...')
    try {
      const res = await fetch(`${API_BASE}/api/public/leads`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ full_name: fullName, phone, address, tariff_code: tariffCode, source: 'public_site' }),
      })
      if (!res.ok) throw new Error(await res.text())
      setStatus('Заявка создана. Оператор свяжется с вами в течение 2 часов.')
    } catch {
      setStatus('API недоступен. Проверьте, запущен ли backend на порту 8000.')
    }
  }

  return (
    <main className="public-page">
      <PublicNav section="Форма подключения" ctaHref="/tariffs" ctaLabel="Тарифы" />

      <section className="connect-hero">
        <div className="connect-hero-media product-shadow">
          <img src="/home-router-mono.jpg" alt="Домашний интернет-шлюз" />
          <div className="connect-hero-badge">2-3 рабочих дня до подключения</div>
        </div>

        <div className="connect-form-panel">
          <div className="public-eyebrow">Новая заявка</div>
          <h1 className="text-hero-display">Подключить ISPNet</h1>
          <p className="text-body text-[var(--muted-strong)]">
            Оставьте контакты, адрес и желаемый тариф. Оператор свяжется с вами и согласует время подключения.
          </p>
          <div className="form-grid">
            <label>
              <span>Ваше имя</span>
              <input type="text" value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="Иван Петров" />
            </label>
            <label>
              <span>Телефон</span>
              <input type="tel" value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+7 999 100-20-30" />
            </label>
            <label className="form-span">
              <span>Адрес подключения</span>
              <input type="text" value={address} onChange={(e) => setAddress(e.target.value)} placeholder="Город, улица, дом" />
            </label>
            <label className="form-span">
              <span>Тариф</span>
              <select value={tariffCode} onChange={(e) => setTariffCode(e.target.value)}>
                {tariffOptions.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
              </select>
            </label>
            <button onClick={submit} className="btn-primary form-span">Отправить заявку</button>
          </div>
          {status && <div className={`form-status ${status.startsWith('Заявка') ? 'form-status--ok' : ''}`}>{status}</div>}
        </div>
      </section>

      <section className="product-tile-parchment">
        <div className="container">
          <div className="section-kicker">
            <div className="public-eyebrow">Процесс</div>
            <h2 className="text-display-lg">Что происходит после отправки.</h2>
          </div>
          <div className="grid-4 public-card-grid">
            {steps.map(([number, title, text]) => (
              <article className="info-card hover-lift" key={number}>
                <span>{number}</span>
                <h3>{title}</h3>
                <p>{text}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="image-band">
        <img src="/fiber-rack-mono.jpg" alt="Оптическая стойка провайдера" />
        <div className="image-band-copy">
          <div className="public-eyebrow public-eyebrow--dark">Контроль подключения</div>
          <h2 className="text-display-lg">Оператор видит новую заявку и переводит её в договор, подключение и обслуживание.</h2>
          <p className="text-body">Внутри системы фиксируются статус заявки, выбранный тариф, адрес подключения и дальнейшие действия сотрудника.</p>
          <Link href="/login" className="btn-primary">Войти в кабинет</Link>
        </div>
      </section>

      <PublicFooter />
    </main>
  )
}
