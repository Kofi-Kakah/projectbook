export type SkeletonVariant =
  | 'panel'
  | 'cards'
  | 'board'
  | 'stats'
  | 'list'
  | 'form'
  | 'inline'

interface LoadingSkeletonProps {
  lines?: number
  count?: number
  variant?: SkeletonVariant
  className?: string
  label?: string
}

function ShimmerLine({
  width = '100%',
  height,
  className = '',
}: {
  width?: string
  height?: string
  className?: string
}) {
  return (
    <span
      className={`loading-skeleton-line ${className}`}
      style={{ width, height }}
      aria-hidden="true"
    />
  )
}

export function LoadingSkeleton({
  lines = 4,
  count,
  variant = 'panel',
  className = '',
  label = 'Loading content',
}: LoadingSkeletonProps) {
  if (variant === 'inline') {
    const itemCount = count ?? lines
    return (
      <div
        className={`loading-skeleton-inline ${className}`}
        role="status"
        aria-label={label}
      >
        {Array.from({ length: itemCount }, (_, index) => (
          <ShimmerLine
            key={index}
            width={`${index === itemCount - 1 ? 62 : 78 + (index % 2) * 12}%`}
            height="12px"
          />
        ))}
        <span className="sr-only">{label}…</span>
      </div>
    )
  }

  if (variant === 'cards') {
    const cardCount = count ?? 3
    return (
      <div
        className={`loading-skeleton-grid ${className}`}
        role="status"
        aria-label={label}
      >
        {Array.from({ length: cardCount }, (_, index) => (
          <div className="loading-skeleton glass-panel" key={index} aria-hidden="true">
            <span className="loading-skeleton-avatar" />
            <span className="loading-skeleton-heading" style={{ width: '58%' }} />
            <ShimmerLine width="92%" />
            <ShimmerLine width="68%" />
            <div className="loading-skeleton-row">
              <ShimmerLine width="32%" height="10px" />
              <ShimmerLine width="26%" height="10px" />
            </div>
          </div>
        ))}
        <span className="sr-only">{label}…</span>
      </div>
    )
  }

  if (variant === 'stats') {
    const statCount = count ?? 6
    return (
      <div
        className={`loading-skeleton-stack ${className}`}
        role="status"
        aria-label={label}
      >
        <div className="admin-stat-grid" aria-hidden="true">
          {Array.from({ length: statCount }, (_, index) => (
            <div className="loading-skeleton glass-panel" key={index}>
              <ShimmerLine width="55%" height="10px" />
              <span className="loading-skeleton-heading" style={{ width: '42%', height: '24px' }} />
            </div>
          ))}
        </div>
        <div className="admin-breakdowns" aria-hidden="true">
          {Array.from({ length: 3 }, (_, index) => (
            <div className="loading-skeleton" key={index}>
              <span className="loading-skeleton-heading" style={{ width: '60%' }} />
              <ShimmerLine width="85%" />
              <ShimmerLine width="72%" />
              <ShimmerLine width="64%" />
            </div>
          ))}
        </div>
        <span className="sr-only">{label}…</span>
      </div>
    )
  }

  if (variant === 'list') {
    const rowCount = count ?? lines
    return (
      <div
        className={`loading-skeleton-stack ${className}`}
        role="status"
        aria-label={label}
      >
        {Array.from({ length: rowCount }, (_, index) => (
          <div className="loading-skeleton loading-skeleton-list-row" key={index} aria-hidden="true">
            <div className="loading-skeleton-row-body">
              <span className="loading-skeleton-heading" style={{ width: `${36 + (index % 3) * 14}%`, height: '14px' }} />
              <ShimmerLine width={`${52 + (index % 2) * 18}%`} height="10px" />
            </div>
            <ShimmerLine width="72px" height="28px" className="loading-skeleton-pill" />
          </div>
        ))}
        <span className="sr-only">{label}…</span>
      </div>
    )
  }

  if (variant === 'form') {
    const fieldCount = count ?? lines
    return (
      <div
        className={`loading-skeleton-stack ${className}`}
        role="status"
        aria-label={label}
      >
        {Array.from({ length: fieldCount }, (_, index) => (
          <div className="loading-skeleton-field" key={index} aria-hidden="true">
            <ShimmerLine width={`${24 + (index % 3) * 10}%`} height="11px" />
            <span className="loading-skeleton-input" />
          </div>
        ))}
        <span className="loading-skeleton-button" aria-hidden="true" />
        <span className="sr-only">{label}…</span>
      </div>
    )
  }

  if (variant === 'board') {
    const columnCount = count ?? 4
    return (
      <div
        className={`kanban-board loading-skeleton-board ${className}`}
        role="status"
        aria-label={label}
      >
        {Array.from({ length: columnCount }, (_, columnIndex) => (
          <div className="kanban-column" key={columnIndex} aria-hidden="true">
            <div className="kanban-column-heading">
              <span className="loading-skeleton-heading" style={{ width: '52%', height: '15px' }} />
              <span className="loading-skeleton-pill-sm" />
            </div>
            <div className="kanban-task-list">
              {Array.from({ length: columnIndex === 0 ? 3 : 2 }, (_, cardIndex) => (
                <div className="kanban-task loading-skeleton-task" key={cardIndex}>
                  <div className="loading-skeleton-row">
                    <ShimmerLine width="30%" height="9px" />
                    <ShimmerLine width="18px" height="14px" />
                  </div>
                  <ShimmerLine width={`${74 + (cardIndex % 2) * 16}%`} height="13px" />
                  <div className="loading-skeleton-row">
                    <ShimmerLine width="56px" height="18px" className="loading-skeleton-pill" />
                    <ShimmerLine width="64px" height="10px" />
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))}
        <span className="sr-only">{label}…</span>
      </div>
    )
  }

  return (
    <div className={`loading-skeleton ${className}`} role="status" aria-label={label}>
      <span className="loading-skeleton-heading" aria-hidden="true" />
      {Array.from({ length: lines }, (_, index) => (
        <ShimmerLine
          key={index}
          width={`${index === lines - 1 ? 58 : 76 + (index % 3) * 8}%`}
        />
      ))}
      <span className="sr-only">{label}…</span>
    </div>
  )
}
