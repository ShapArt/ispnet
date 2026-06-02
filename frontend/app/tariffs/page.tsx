import Link from 'next/link'
import { PublicFooter, PublicNav } from '@/components/PublicChrome'

const tariffs = [
  {
    code: 'HOME_300',
    name: 'Дом 300',
    speed: '300 Мбит/с',
    price: '490 ₽',
    badge: 'старт',
    features: ['Wi-Fi 6 роутер опционально', 'до 6 активных устройств', 'чат поддержки'],
  },
  {
    code: 'HOME_700',
    name: 'Дом 700',
    speed: '700 Мбит/с',
    price: '690 ₽',
    badge: 'популярный',
    features: ['4K и игровые приставки', 'приоритетная диагностика', 'статический IP опционально'],
  },
  {
    code: 'PRO_1000',
    name: 'PRO 1000',
    speed: '1 Гбит/с',
    price: '890 ₽',
    badge: 'максимум',
    features: ['удалённая работа и NAS', 'IPv6 ready', 'SLA-контроль'],
  },
  {
    code: 'SMB_STATIC',
    name: 'SMB Static',
    speed: '500 Мбит/с',
    price: '1490 ₽',
    badge: 'бизнес',
    features: ['статический IP включён', 'договор для юрлиц', 'расширенная поддержка'],
  },
]

export default function TariffsPage() {
  return (
    <main className="public-page">
      <PublicNav section="Тарифные планы" ctaHref="/connect" ctaLabel="Заявка" />

      <section className="public-hero public-hero--clean">
        <div className="public-hero-inner">
          <div className="hero-copy fade-in">
            <div className="public-eyebrow">Дом, офис, статический IP</div>
            <h1 className="text-hero-display">Тарифы ISPNet</h1>
            <p className="tile-tagline text-lead">
              Короткий набор тарифов для дома и малого офиса: видно скорость, цену и условия подключения.
            </p>
            <div className="tile-ctas">
              <Link href="/connect" className="btn-primary">Подключить</Link>
              <Link href="/coverage" className="btn-secondary-pill">Проверить покрытие</Link>
            </div>
          </div>
          <div className="tariff-photo-panel product-shadow">
            <img src="/home-router-mono.jpg" alt="Домашний шлюз и Wi-Fi роутер" />
            <div className="tariff-photo-note">
              <b>от 490 ₽</b>
              <span>заявка создаётся в CRM и видна оператору</span>
            </div>
          </div>
        </div>
      </section>

      <section className="product-tile-parchment">
        <div className="container">
          <div className="section-kicker">
            <div className="public-eyebrow">Сравнение</div>
            <h2 className="text-display-lg">Выберите сценарий подключения.</h2>
          </div>
          <div className="grid-4 public-card-grid">
            {tariffs.map((tariff) => (
              <article key={tariff.code} className="tariff-card hover-lift">
                <div className="tariff-card-top">
                  <span className="badge">{tariff.badge}</span>
                  <b>{tariff.speed}</b>
                </div>
                <h3>{tariff.name}</h3>
                <div className="tariff-price">{tariff.price}<span>/мес.</span></div>
                <ul>
                  {tariff.features.map((feature) => <li key={feature}>{feature}</li>)}
                </ul>
                <Link href={`/connect?tariff=${tariff.code}`} className="btn-primary">Выбрать</Link>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="product-tile-dark">
        <div className="tile-content">
          <div className="public-eyebrow public-eyebrow--dark">Что включено</div>
          <h2 className="text-display-lg">Не только скорость, но и управляемый сервис.</h2>
          <div className="feature-grid">
            <article className="dark-feature"><h3>99.95% SLA</h3><p>Контроль доступности и очереди обращений в единой панели.</p></article>
            <article className="dark-feature"><h3>Поддержка 24/7</h3><p>Заявки, комментарии, статусы и SLA фиксируются в базе.</p></article>
            <article className="dark-feature"><h3>Аудит действий</h3><p>Ключевые изменения попадают в журнал для разборов и защиты.</p></article>
          </div>
        </div>
      </section>

      <section className="product-tile-light">
        <div className="tile-content">
          <div className="public-eyebrow">Подключение</div>
          <h2 className="text-display-lg">Выберите тариф, оставьте контакты и адрес. Оператор свяжется для согласования подключения.</h2>
          <Link href="/connect" className="btn-primary mt-5">Оставить заявку</Link>
        </div>
      </section>

      <PublicFooter />
    </main>
  )
}
