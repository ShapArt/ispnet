import Link from 'next/link'

export function PublicNav({ section, ctaHref = '/connect', ctaLabel = 'Подключить' }: { section: string; ctaHref?: string; ctaLabel?: string }) {
  return (
    <>
      <nav className="global-nav" aria-label="Публичная навигация">
        <Link href="/" className="nav-logo">ISPNet</Link>
        <div className="global-nav-links">
          <Link href="/tariffs">Тарифы</Link>
          <Link href="/coverage">Покрытие</Link>
          <Link href="/connect">Подключить</Link>
          <Link href="/login">Кабинет</Link>
        </div>
      </nav>
      <div className="sub-nav-frosted">
        <div className="sub-nav-category">{section}</div>
        <Link href="/tariffs" className="text-link">Тарифы</Link>
        <Link href={ctaHref} className="btn-primary">{ctaLabel}</Link>
      </div>
    </>
  )
}

export function PublicFooter() {
  return (
    <footer className="footer">
      <div className="container">
        <div className="footer-columns">
          <div className="footer-column">
            <h3>ISPNet</h3>
            <Link href="/">Главная</Link>
            <Link href="/tariffs">Тарифы</Link>
            <Link href="/coverage">Покрытие</Link>
            <Link href="/connect">Подключение</Link>
          </div>
          <div className="footer-column">
            <h3>Абонентам</h3>
            <Link href="/login">Личный кабинет</Link>
            <a href="mailto:support@ispnet.local">support@ispnet.local</a>
            <a href="tel:+79001234567">+7 900 123-45-67</a>
          </div>
          <div className="footer-column">
            <h3>Система</h3>
            <Link href="/dashboard">Панель оператора</Link>
            <Link href="/customers">CRM</Link>
            <Link href="/billing">Биллинг</Link>
            <Link href="/noc">NOC</Link>
          </div>
          <div className="footer-column">
            <h3>Проверка проекта</h3>
            <a href="http://localhost:8000/api/docs">Swagger API</a>
            <Link href="/security">Безопасность</Link>
            <Link href="/audit">Аудит</Link>
            <Link href="/reports">Отчёты</Link>
          </div>
        </div>
        <div className="footer-legal">
          <p>© 2026 ISPNet Control. Курсовой проект провайдера связи: публичный сайт, CRM, биллинг, NOC, поддержка и аудит.</p>
        </div>
      </div>
    </footer>
  )
}
