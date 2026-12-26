export default function StatCard({ title, value, note, icon: Icon, tone = 'cyan' }) {
  return (
    <article className="stat-card">
      <div className="stat-card-top">
        <span>{title}</span>
        {Icon && (
          <span className={`stat-icon ${tone}`}>
            <Icon size={17} />
          </span>
        )}
      </div>
      <div className="stat-value">{value}</div>
      {note && <div className="stat-note">{note}</div>}
    </article>
  )
}
