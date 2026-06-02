export default function StatCard({ label, value, hint, tone = 'accent' }: { label: string; value: React.ReactNode; hint?: string; tone?: 'accent' | 'ok' | 'warn' | 'danger' }) {
  const color = tone === 'ok' ? 'var(--ok)' : tone === 'warn' ? 'var(--warn)' : tone === 'danger' ? 'var(--danger)' : 'var(--primary)'
  return (
    <div className="data-panel hover-lift">
      <div className="mb-5 h-1 w-12 rounded-full" style={{ background: color }} />
      <div className="text-caption" style={{ color: 'var(--muted)' }}>{label}</div>
      <div className="mt-2 text-display-lg">{value}</div>
      {hint && <div className="mt-2 text-caption" style={{ color: 'var(--muted)' }}>{hint}</div>}
    </div>
  )
}
