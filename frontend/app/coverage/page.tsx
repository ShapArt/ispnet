import Link from 'next/link'
import { PublicFooter, PublicNav } from '@/components/PublicChrome'

const coverageStats = [
  ['12', 'районов покрытия'],
  ['48', 'сетевых узлов'],
  ['3', 'типа доступа'],
]

const zones = [
  ['FTTH', 'оптика до квартиры', 'максимальная скорость и низкая задержка'],
  ['FTTB', 'оптика до дома', 'быстрое подключение в многоквартирных домах'],
  ['SMB', 'малый бизнес', 'статические адреса и договор для юрлиц'],
]

export default function CoveragePage() {
  return (
    <main className="public-page">
      <PublicNav section="Карта покрытия" ctaHref="/connect" ctaLabel="Проверить адрес" />

      <section className="public-hero public-hero--clean">
        <div className="public-hero-inner">
          <div className="hero-copy fade-in">
            <div className="public-eyebrow">Москва и районы подключения</div>
            <h1 className="text-hero-display">Покрытие ISPNet</h1>
            <p className="tile-tagline text-lead">
              Покажите на защите не просто таблицы, а понятную витрину: клиент проверяет адрес, оператор видит заявку, инженер привязывает порт.
            </p>
            <div className="tile-ctas">
              <Link href="/connect" className="btn-primary">Проверить адрес</Link>
              <Link href="/tariffs" className="btn-secondary-pill">Смотреть тарифы</Link>
            </div>
          </div>
          <div className="coverage-photo-panel product-shadow">
            <img src="/fiber-rack-mono.jpg" alt="Подготовка оптического подключения" />
          </div>
        </div>
      </section>

      <section className="product-tile-parchment">
        <div className="container">
          <div className="coverage-layout">
            <div className="coverage-map-shell">
              <img src="/coverage-map.svg" alt="Схема покрытия сети ISPNet" />
            </div>
            <div className="coverage-copy">
              <div className="public-eyebrow">Сеть</div>
              <h2 className="text-display-lg">Покрытие собрано вокруг узлов, портов и договоров.</h2>
              <p className="text-body">
                Внутри системы NOC хранит узлы и порты, CRM хранит абонентов, а provisioning связывает договор с конкретным подключением.
              </p>
              <div className="metric-ribbon metric-ribbon--stack">
                {coverageStats.map(([value, label]) => (
                  <div key={label}><b>{value}</b><span>{label}</span></div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="product-tile-light">
        <div className="tile-content">
          <div className="public-eyebrow">Типы подключения</div>
          <h2 className="text-display-lg">Одна публичная форма подходит для разных сценариев.</h2>
          <div className="grid-3 public-card-grid">
            {zones.map(([name, title, text]) => (
              <article className="info-card hover-lift" key={name}>
                <span>{name}</span>
                <h3>{title}</h3>
                <p>{text}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="product-tile-dark">
        <div className="tile-content">
          <div className="public-eyebrow public-eyebrow--dark">Следующий шаг</div>
          <h2 className="text-display-lg">Оставьте адрес, и оператор проверит возможность подключения.</h2>
          <Link href="/connect" className="btn-primary mt-5">Оставить заявку</Link>
        </div>
      </section>

      <PublicFooter />
    </main>
  )
}
