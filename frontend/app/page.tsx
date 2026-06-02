import Link from 'next/link'
import { PublicFooter, PublicNav } from '@/components/PublicChrome'

const plans = [
  { name: 'Дом 300', speed: '300 Мбит/с', price: '490 ₽', text: 'Для учёбы, звонков, сериалов и стабильного домашнего офиса.' },
  { name: 'Дом 700', speed: '700 Мбит/с', price: '690 ₽', text: 'Для семьи, 4K, консолей и нескольких рабочих мест одновременно.' },
  { name: 'PRO 1000', speed: '1 Гбит/с', price: '890 ₽', text: 'Для игр, NAS, стриминга, резервных копий и плотной домашней сети.' },
]

const metrics = [
  ['99.95%', 'целевой SLA'],
  ['2 часа', 'контакт по заявке'],
  ['24/7', 'мониторинг NOC'],
]

export default function Home() {
  return (
    <main className="public-page">
      <PublicNav section="Домашний интернет" />

      <section className="public-hero public-hero--warm">
        <div className="public-hero-inner">
          <div className="hero-copy fade-in">
            <div className="public-eyebrow">Оптика до квартиры, личный кабинет и поддержка</div>
            <h1 className="text-hero-display">ISPNet</h1>
            <p className="tile-tagline text-lead">
              Сервис интернет-провайдера: пользователь выбирает тариф, оставляет заявку, а оператор видит её в рабочей системе.
            </p>
            <div className="tile-ctas">
              <Link href="/connect" className="btn-primary">Оставить заявку</Link>
              <Link href="/tariffs" className="btn-secondary-pill">Выбрать тариф</Link>
            </div>
            <div className="metric-ribbon" aria-label="Ключевые показатели">
              {metrics.map(([value, label]) => (
                <div key={label}>
                  <b>{value}</b>
                  <span>{label}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="photo-stage product-shadow" aria-label="Монтаж и оборудование сети ISPNet">
            <img className="photo-card-main" src="/fiber-rack-mono.jpg" alt="Монтаж оптических линий связи" />
            <div className="photo-card-mini photo-card-mini--top">
              <img src="/home-router-mono.jpg" alt="Домашний роутер с активным подключением" />
              <span>Wi-Fi дома</span>
            </div>
            <div className="photo-card-mini photo-card-mini--bottom">
              <img src="/fiber-rack-mono.jpg" alt="Оптическая стойка провайдера" />
              <span>NOC 24/7</span>
            </div>
          </div>
        </div>
      </section>

      <section className="product-tile-dark">
        <div className="tile-content">
          <div className="public-eyebrow public-eyebrow--dark">От заявки до счёта</div>
          <h2 className="text-display-lg">Заявка с сайта сразу попадает в операционную систему провайдера.</h2>
          <div className="process-grid">
            {['Заявка с сайта', 'CRM и договор', 'Порт и услуга', 'Счёт и поддержка'].map((item, index) => (
              <article className="process-card" key={item}>
                <span>{String(index + 1).padStart(2, '0')}</span>
                <h3>{item}</h3>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="product-tile-parchment">
        <div className="tile-content">
          <div className="public-eyebrow">Тарифы без перегруза</div>
          <h2 className="text-display-lg">Три понятных сценария для дома и малого офиса.</h2>
          <div className="grid-3 public-card-grid">
            {plans.map((plan) => (
              <article key={plan.name} className="tariff-card hover-lift">
                <div className="badge">{plan.speed}</div>
                <h3>{plan.name}</h3>
                <p>{plan.text}</p>
                <div className="tariff-price">{plan.price}<span>/мес.</span></div>
                <Link href={`/connect?tariff=${plan.name === 'PRO 1000' ? 'PRO_1000' : plan.name === 'Дом 700' ? 'HOME_700' : 'HOME_300'}`} className="btn-primary">Подключить</Link>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="image-band">
        <img src="/fiber-rack-mono.jpg" alt="Оптическая стойка провайдера" />
        <div className="image-band-copy">
          <div className="public-eyebrow public-eyebrow--dark">Инфраструктура</div>
          <h2 className="text-display-lg">Снаружи простой сайт, внутри связанная работа CRM, биллинга и сети.</h2>
          <p className="text-body">
            Абоненты, договоры, порты, счета, платежи, обращения, SLA и аудит хранятся в одной базе и связаны между собой.
          </p>
          <Link href="/login" className="btn-primary">Открыть кабинет</Link>
        </div>
      </section>

      <PublicFooter />
    </main>
  )
}
