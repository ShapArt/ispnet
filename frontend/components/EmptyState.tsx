export default function EmptyState({ title, detail, description }: { title: string; detail?: string; description?: string }) {
  const text = detail ?? description
  return (
    <div className="rounded-[8px] border border-dashed border-[var(--hairline)] bg-[var(--surface-pearl)] px-6 py-14 text-center">
      <div className="text-tagline">{title}</div>
      {text && <div className="text-body mx-auto mt-2 max-w-xl text-[var(--muted)]">{text}</div>}
    </div>
  )
}
