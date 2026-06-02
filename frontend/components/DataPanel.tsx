export default function DataPanel({ title, badge, children }: { title: string; badge?: string; children: React.ReactNode }) {
  return (
    <section className="data-panel hover-lift">
      <div className="mb-5 flex items-center justify-between gap-3">
        <h2 className="text-tagline">{title}</h2>
        {badge && <span className="badge">{badge}</span>}
      </div>
      {children}
    </section>
  )
}
