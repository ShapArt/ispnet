export default function NewActionButton({ children, disabled, onClick }: { children: React.ReactNode; disabled?: boolean; onClick?: () => void }) {
  return <button type="button" disabled={disabled} onClick={onClick} className="btn w-full disabled:cursor-not-allowed disabled:opacity-50">{children}</button>
}
