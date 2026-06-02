export default function SectionHeader({ eyebrow, title, subtitle }: { eyebrow?: string; title: string; subtitle?: string }) {
  return (
    <div className="fade-in mb-7">
      {eyebrow && <div className="badge mb-4 w-fit">{eyebrow}</div>}
      <h1 className="text-display-lg">{title}</h1>
      {subtitle && <p className="text-body mt-3 max-w-4xl text-[var(--muted-strong)]">{subtitle}</p>}
    </div>
  )
}
