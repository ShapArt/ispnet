export default function ErrorBanner({ message }: { message: string }) {
  return (
    <div className="mt-4 rounded-[8px] border border-[rgba(180,35,24,.24)] bg-white p-4 text-sm text-[var(--danger)]">
      {message}
    </div>
  )
}
