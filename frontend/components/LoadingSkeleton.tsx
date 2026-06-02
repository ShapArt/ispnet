export function LoadingSkeleton({ rows = 3 }: { rows?: number }) {
  return <div className="space-y-3">{Array.from({ length: rows }).map((_, i) => <div key={i} className="h-12 rounded-[8px] shimmer" />)}</div>
}

export function TableSkeletonRows({ rows = 4, columns = 4, cols }: { rows?: number; columns?: number; cols?: number }) {
  const columnCount = cols ?? columns
  return (
    <div className="table-wrap">
      <table aria-hidden="true"><tbody>{Array.from({ length: rows }).map((_, row) => (
        <tr key={row}>{Array.from({ length: columnCount }).map((__, column) => <td key={column}><div className="h-4 rounded-[8px] shimmer" /></td>)}</tr>
      ))}</tbody></table>
    </div>
  )
}
