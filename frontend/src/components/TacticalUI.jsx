import { AlertCircle, Loader2 } from 'lucide-react'

export function SectionHeader({ title, subtitle, actions }) {
  return (
    <div className="section-header">
      <div>
        <h2>{title}</h2>
        {subtitle && <p className="section-subtitle">{subtitle}</p>}
      </div>
      {actions && (
        <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
          {actions}
        </div>
      )}
    </div>
  )
}

export function TacticalCard({ title, action, children, className = '', style }) {
  return (
    <div className={`tactical-card ${className}`} style={style}>
      {(title || action) && (
        <div className="panel-header">
          {title && <h3 className="panel-title">{title}</h3>}
          {action}
        </div>
      )}
      {children}
    </div>
  )
}

export function StatusIndicator({ label, tone = 'pending' }) {
  const cls =
    tone === 'online' || tone === 'Available' || tone === 'Rescued' || tone === 'Completed'
      ? 'badge badge-low'
      : tone === 'Busy' || tone === 'High' || tone === 'Medium'
        ? 'badge badge-high'
        : tone === 'Critical' || tone === 'Offline' || tone === 'offline'
          ? 'badge badge-critical'
          : tone === 'Active' || tone === 'In Progress'
            ? 'badge badge-active'
            : 'badge badge-pending'
  return <span className={cls}>{label}</span>
}

export function TelemetryPanel({ items }) {
  return (
    <section className="telemetry-strip" aria-label="Operational Telemetry">
      {items.map((item) => {
        const Icon = item.icon
        return (
          <div key={item.label} className={`telemetry-cell tone-${item.tone || 'tactical'}`}>
            <div className="telemetry-label">
              <span>{item.label}</span>
              {Icon && <Icon size={14} />}
            </div>
            <div className="telemetry-value">{item.value}</div>
            {item.sub && <div className="telemetry-sub">{item.sub}</div>}
          </div>
        )
      })}
    </section>
  )
}

export function EmptyState({ message }) {
  return (
    <div className="tactical-empty">
      <AlertCircle size={18} />
      <span>{message}</span>
    </div>
  )
}

export function LoadingState({ message = 'Synchronizing operational data...' }) {
  return (
    <div className="tactical-loading">
      <Loader2 size={18} />
      <span>{message}</span>
    </div>
  )
}
