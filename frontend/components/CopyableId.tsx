'use client'

import { useState } from 'react'

export default function CopyableId({ value }: { value: string }) {
  const [copied, setCopied] = useState(false)
  const short = value.slice(0, 8)

  return (
    <button
      type="button"
      title="Copy ID"
      className="inline-flex items-center gap-2 rounded-[8px] border border-[var(--border)] bg-[var(--panel2)] px-2 py-1 font-mono text-xs text-[var(--muted)] transition"
      onClick={async () => {
        if (!navigator.clipboard) return
        await navigator.clipboard.writeText(value)
        setCopied(true)
        window.setTimeout(() => setCopied(false), 1200)
      }}
    >
      <span>{short}</span>
      <span className="text-[10px]">{copied ? 'Copied' : 'Copy'}</span>
    </button>
  )
}
