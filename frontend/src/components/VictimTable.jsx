import { CheckCircle2, Trash2 } from 'lucide-react'

function priorityClass(priority) {
  return `badge badge-${priority.toLowerCase()}`
}

function statusClass(status) {
  return `badge badge-${status.toLowerCase().replace(/\s+/g, '-')}`
}

export default function VictimTable({
  victims,
  compact = false,
  onToggleRescued,
  onDelete,
}) {
  if (victims.length === 0) {
    return (
      <div className="notice-box">
        No victim records stored in the database yet.
      </div>
    )
  }

  return (
    <div className="table-wrap">
      <table className={compact ? 'compact' : ''}>
        <thead>
          <tr>
            <th>ID</th>
            <th>Identifier</th>
            <th>Coordinates</th>
            <th>Priority</th>
            <th>Status</th>
            {(onToggleRescued || onDelete) && <th>Actions</th>}
          </tr>
        </thead>
        <tbody>
          {victims.map((victim) => (
            <tr key={victim.id}>
              <td>
                <strong>#{victim.id}</strong>
              </td>
              <td>{victim.identifier}</td>
              <td>
                {victim.latitude.toFixed(4)}, {victim.longitude.toFixed(4)}
              </td>
              <td>
                <span className={priorityClass(victim.priority)}>
                  {victim.priority}
                </span>
              </td>
              <td>
                <span className={statusClass(victim.status)}>
                  {victim.status}
                </span>
              </td>
              {(onToggleRescued || onDelete) && (
                <td>
                  <div style={{ display: 'flex', gap: '0.4rem' }}>
                    {onToggleRescued && (
                      <button
                        type="button"
                        className="btn btn-ghost btn-sm"
                        onClick={() => onToggleRescued(victim)}
                        title="Toggle rescue status"
                      >
                        <CheckCircle2 size={14} />
                        {victim.status === 'Rescued' ? 'Reopen' : 'Mark Rescued'}
                      </button>
                    )}
                    {onDelete && (
                      <button
                        type="button"
                        className="btn btn-danger btn-sm"
                        onClick={() => onDelete(victim.id)}
                        aria-label={`Remove victim ${victim.id}`}
                      >
                        <Trash2 size={14} />
                      </button>
                    )}
                  </div>
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
