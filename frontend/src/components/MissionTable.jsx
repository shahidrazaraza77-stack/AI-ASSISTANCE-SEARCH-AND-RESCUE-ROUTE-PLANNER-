export default function MissionTable({
  missions,
  teams = [],
  compact = false,
  onCycleStatus,
}) {
  if (missions.length === 0) {
    return (
      <div className="notice-box">
        No missions stored in the database yet.
      </div>
    )
  }

  const teamName = (teamId) => {
    if (!teamId) return 'Unassigned'
    const found = teams.find((t) => t.id === teamId)
    return found ? found.name : `Team #${teamId}`
  }

  return (
    <div className="table-wrap">
      <table className={compact ? 'compact' : ''}>
        <thead>
          <tr>
            <th>ID</th>
            <th>Mission Name</th>
            <th>Destination</th>
            <th>Priority</th>
            <th>Status</th>
            <th>Assigned Team</th>
            <th>Created</th>
            {onCycleStatus && <th>Action</th>}
          </tr>
        </thead>
        <tbody>
          {missions.map((mission) => (
            <tr key={mission.id}>
              <td>
                <strong>#{mission.id}</strong>
              </td>
              <td>{mission.name}</td>
              <td>
                {mission.destination_latitude.toFixed(4)},{' '}
                {mission.destination_longitude.toFixed(4)}
              </td>
              <td>
                <span className={`badge badge-${mission.priority.toLowerCase()}`}>
                  {mission.priority}
                </span>
              </td>
              <td>
                <span className={`badge badge-${mission.status.toLowerCase()}`}>
                  {mission.status}
                </span>
              </td>
              <td>{teamName(mission.rescue_team_id)}</td>
              <td>{new Date(mission.created_at).toLocaleDateString()}</td>
              {onCycleStatus && (
                <td>
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    onClick={() => onCycleStatus(mission)}
                  >
                    {mission.status === 'Active' ? 'Complete' : 'Reactivate'}
                  </button>
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
