import { Trash2 } from 'lucide-react'

export default function Analytics({
  victims,
  missions,
  obstacles,
  hazards,
  routeHistory,
  onDeleteRouteRecord,
}) {
  const totalVictims = victims.length || 1
  const rescuedCount = victims.filter((v) => v.status === 'Rescued').length
  const inProgressCount = victims.filter((v) => v.status === 'In Progress').length
  const pendingCount = victims.filter((v) => v.status === 'Pending').length

  const astarCount = routeHistory.filter((r) => r.algorithm === 'astar').length
  const dijkstraCount = routeHistory.filter((r) => r.algorithm === 'dijkstra').length

  return (
    <>
      <div className="section-header">
        <div>
          <h2>Analytics &amp; Route History</h2>
          <p className="section-subtitle">
            Computed directly from persisted SQLite records
          </p>
        </div>
      </div>

      <section className="two-col-grid">
        <div className="panel">
          <h3 className="panel-title" style={{ marginBottom: '1rem' }}>
            Rescue Status Breakdown
          </h3>
          {victims.length === 0 ? (
            <div className="notice-box">No victim records in database.</div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.85rem' }}>
              <div className="bar-row">
                <span>Rescued</span>
                <div className="bar-track">
                  <div
                    className="bar-fill"
                    style={{
                      width: `${Math.round((rescuedCount / totalVictims) * 100)}%`,
                      background: '#22c55e',
                    }}
                  />
                </div>
                <span>{rescuedCount}</span>
              </div>
              <div className="bar-row">
                <span>In Progress</span>
                <div className="bar-track">
                  <div
                    className="bar-fill"
                    style={{
                      width: `${Math.round((inProgressCount / totalVictims) * 100)}%`,
                      background: '#3b82f6',
                    }}
                  />
                </div>
                <span>{inProgressCount}</span>
              </div>
              <div className="bar-row">
                <span>Pending</span>
                <div className="bar-track">
                  <div
                    className="bar-fill"
                    style={{
                      width: `${Math.round((pendingCount / totalVictims) * 100)}%`,
                      background: '#ef4444',
                    }}
                  />
                </div>
                <span>{pendingCount}</span>
              </div>
            </div>
          )}
        </div>

        <div className="panel">
          <h3 className="panel-title" style={{ marginBottom: '1rem' }}>
            Stored Resource &amp; Algorithm Counts
          </h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem', fontSize: '0.88rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', padding: '0.45rem 0.65rem', background: '#090e1a', borderRadius: '6px' }}>
              <span>Total Missions</span>
              <strong>{missions.length}</strong>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', padding: '0.45rem 0.65rem', background: '#090e1a', borderRadius: '6px' }}>
              <span>Active Obstacles / Hazard Zones</span>
              <strong>
                {obstacles.filter((o) => o.is_active).length} /{' '}
                {hazards.filter((h) => h.is_active).length}
              </strong>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', padding: '0.45rem 0.65rem', background: '#090e1a', borderRadius: '6px' }}>
              <span>Recorded Routes (A* / Dijkstra)</span>
              <strong>
                {routeHistory.length} ({astarCount} A* / {dijkstraCount} Dijkstra)
              </strong>
            </div>
          </div>
        </div>
      </section>

      <div className="panel">
        <h3 className="panel-title" style={{ marginBottom: '0.75rem' }}>
          Persisted Route History ({routeHistory.length})
        </h3>
        {routeHistory.length === 0 ? (
          <div className="notice-box">
            No routes recorded yet. Calculate a route in Route Planner to persist metrics here.
          </div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Engine</th>
                  <th>Algorithm</th>
                  <th>Strategy</th>
                  <th>Distance / Steps</th>
                  <th>Move Cost</th>
                  <th>Risk Cost</th>
                  <th>Total Cost</th>
                  <th>Explored</th>
                  <th>Time (ms)</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {routeHistory.map((rec) => (
                  <tr key={rec.id}>
                    <td><strong>#{rec.id}</strong></td>
                    <td>
                      <span className={`badge ${rec.routing_engine === 'road_network' ? 'badge-active' : 'badge-medium'}`}>
                        {rec.routing_engine === 'road_network' ? 'ROAD' : 'GRID'}
                      </span>
                    </td>
                    <td>{rec.algorithm.toUpperCase()}</td>
                    <td>{rec.strategy}</td>
                    <td>
                      {rec.distance_m != null
                        ? `${rec.distance_m.toFixed(1)} m`
                        : `${rec.path_length} steps`}
                    </td>
                    <td>{rec.movement_cost}</td>
                    <td>{rec.risk_cost}</td>
                    <td><strong>{rec.total_cost}</strong></td>
                    <td>{rec.explored_nodes}</td>
                    <td>{rec.execution_time_ms}</td>
                    <td>
                      <button
                        type="button"
                        className="btn btn-danger btn-sm"
                        onClick={() => onDeleteRouteRecord(rec.id)}
                        aria-label={`Delete route record ${rec.id}`}
                      >
                        <Trash2 size={14} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  )
}
