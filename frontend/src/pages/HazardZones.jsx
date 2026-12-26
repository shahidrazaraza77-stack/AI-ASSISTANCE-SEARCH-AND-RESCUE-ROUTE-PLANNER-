import { useState } from 'react'
import { Plus, Trash2 } from 'lucide-react'
import { HAZARD_ZONE_TYPES, OBSTACLE_TYPES } from '../services/demoData.js'

export default function HazardZones({
  obstacles,
  hazards,
  settings,
  onAddObstacle,
  onToggleObstacle,
  onDeleteObstacle,
  onAddHazard,
  onToggleHazard,
  onDeleteHazard,
}) {
  const [entryKind, setEntryKind] = useState('obstacle')
  const [type, setType] = useState(OBSTACLE_TYPES[0])
  const [severity, setSeverity] = useState('High')
  const [lat, setLat] = useState('30.3180')
  const [lng, setLng] = useState('78.0340')
  const [radiusMeters, setRadiusMeters] = useState('180')
  const [error, setError] = useState('')

  const handleKindChange = (kind) => {
    setEntryKind(kind)
    setType(kind === 'obstacle' ? OBSTACLE_TYPES[0] : HAZARD_ZONE_TYPES[0])
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    const parsedLat = Number(lat)
    const parsedLng = Number(lng)
    const parsedRadius = Number(radiusMeters)

    if (Number.isNaN(parsedLat) || parsedLat < -90 || parsedLat > 90) {
      setError('Latitude must be between -90 and 90.')
      return
    }
    if (Number.isNaN(parsedLng) || parsedLng < -180 || parsedLng > 180) {
      setError('Longitude must be between -180 and 180.')
      return
    }

    setError('')
    if (entryKind === 'obstacle') {
      await onAddObstacle({
        obstacle_type: type,
        latitude: parsedLat,
        longitude: parsedLng,
        description: 'Added via Hazard Zones panel',
      })
    } else {
      if (Number.isNaN(parsedRadius) || parsedRadius <= 0 || parsedRadius > 50000) {
        setError('Radius must be between 1 and 50000 meters.')
        return
      }
      await onAddHazard({
        hazard_type: type,
        latitude: parsedLat,
        longitude: parsedLng,
        severity,
        radius: parsedRadius,
        description: 'Manually entered simulated hazard',
      })
    }
  }

  return (
    <>
      <div className="section-header">
        <div>
          <h2>Obstacles &amp; Hazard Zones</h2>
          <p className="section-subtitle">
            Persisted in SQLite via /api/obstacles and /api/hazards
          </p>
        </div>
      </div>

      <div className="split-layout">
        <div className="panel">
          <h3 className="panel-title" style={{ marginBottom: '1rem' }}>
            Register Obstacle or Hazard
          </h3>
          <form className="form-grid" onSubmit={handleSubmit} noValidate>
            <div className="form-field">
              <label htmlFor="entry-kind">Category</label>
              <select
                id="entry-kind"
                className="select"
                value={entryKind}
                onChange={(e) => handleKindChange(e.target.value)}
              >
                <option value="obstacle">Blocked Obstacle</option>
                <option value="hazard">Simulated Hazard Zone</option>
              </select>
            </div>

            <div className="form-field">
              <label htmlFor="haz-type">Type</label>
              <select
                id="haz-type"
                className="select"
                value={type}
                onChange={(e) => setType(e.target.value)}
              >
                {(entryKind === 'obstacle' ? OBSTACLE_TYPES : HAZARD_ZONE_TYPES).map(
                  (t) => (
                    <option key={t} value={t}>
                      {t}
                    </option>
                  ),
                )}
              </select>
            </div>

            {entryKind === 'hazard' && (
              <div className="two-col-grid" style={{ gap: '0.75rem' }}>
                <div className="form-field">
                  <label htmlFor="haz-severity">Severity</label>
                  <select
                    id="haz-severity"
                    className="select"
                    value={severity}
                    onChange={(e) => setSeverity(e.target.value)}
                  >
                    <option value="Critical">Critical</option>
                    <option value="High">High</option>
                    <option value="Medium">Medium</option>
                    <option value="Low">Low</option>
                  </select>
                </div>
                <div className="form-field">
                  <label htmlFor="haz-radius">Radius (m)</label>
                  <input
                    id="haz-radius"
                    type="number"
                    className="input"
                    value={radiusMeters}
                    onChange={(e) => setRadiusMeters(e.target.value)}
                  />
                </div>
              </div>
            )}

            <div className="two-col-grid" style={{ gap: '0.75rem' }}>
              <div className="form-field">
                <label htmlFor="haz-lat">Latitude</label>
                <input
                  id="haz-lat"
                  className="input"
                  value={lat}
                  onChange={(e) => setLat(e.target.value)}
                />
              </div>
              <div className="form-field">
                <label htmlFor="haz-lng">Longitude</label>
                <input
                  id="haz-lng"
                  className="input"
                  value={lng}
                  onChange={(e) => setLng(e.target.value)}
                />
              </div>
            </div>

            {error && <div className="form-error">{error}</div>}

            <button type="submit" className="btn btn-primary">
              <Plus size={16} />
              Save {entryKind === 'obstacle' ? 'Obstacle' : 'Hazard Zone'}
            </button>
          </form>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
          <div className="panel">
            <h3 className="panel-title" style={{ marginBottom: '0.85rem' }}>
              Obstacles ({obstacles.length})
            </h3>
            {obstacles.length === 0 ? (
              <div className="notice-box">No obstacles stored in database.</div>
            ) : (
              <div className="table-wrap">
                <table className={settings.compactTables ? 'compact' : ''}>
                  <thead>
                    <tr>
                      <th>ID</th>
                      <th>Type</th>
                      <th>Coordinates</th>
                      <th>Status</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {obstacles.map((obs) => (
                      <tr key={obs.id}>
                        <td><strong>#{obs.id}</strong></td>
                        <td>{obs.obstacle_type}</td>
                        <td>{obs.latitude.toFixed(4)}, {obs.longitude.toFixed(4)}</td>
                        <td>
                          <span className={`badge ${obs.is_active ? 'badge-critical' : 'badge-low'}`}>
                            {obs.is_active ? 'Active' : 'Cleared'}
                          </span>
                        </td>
                        <td>
                          <div style={{ display: 'flex', gap: '0.4rem' }}>
                            <button
                              type="button"
                              className="btn btn-ghost btn-sm"
                              onClick={() => onToggleObstacle(obs)}
                            >
                              {obs.is_active ? 'Clear' : 'Reactivate'}
                            </button>
                            <button
                              type="button"
                              className="btn btn-danger btn-sm"
                              onClick={() => onDeleteObstacle(obs.id)}
                            >
                              <Trash2 size={14} />
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          <div className="panel">
            <h3 className="panel-title" style={{ marginBottom: '0.85rem' }}>
              Hazard Zones ({hazards.length})
            </h3>
            {hazards.length === 0 ? (
              <div className="notice-box">No hazard zones stored in database.</div>
            ) : (
              <div className="table-wrap">
                <table className={settings.compactTables ? 'compact' : ''}>
                  <thead>
                    <tr>
                      <th>ID</th>
                      <th>Type</th>
                      <th>Severity</th>
                      <th>Radius</th>
                      <th>Status</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {hazards.map((hazard) => (
                      <tr key={hazard.id}>
                        <td><strong>#{hazard.id}</strong></td>
                        <td>{hazard.hazard_type}</td>
                        <td>
                          <span className={`badge badge-${hazard.severity.toLowerCase()}`}>
                            {hazard.severity}
                          </span>
                        </td>
                        <td>{hazard.radius}m</td>
                        <td>
                          <span className={`badge ${hazard.is_active ? 'badge-critical' : 'badge-low'}`}>
                            {hazard.is_active ? 'Active' : 'Cleared'}
                          </span>
                        </td>
                        <td>
                          <div style={{ display: 'flex', gap: '0.4rem' }}>
                            <button
                              type="button"
                              className="btn btn-ghost btn-sm"
                              onClick={() => onToggleHazard(hazard)}
                            >
                              {hazard.is_active ? 'Clear' : 'Reactivate'}
                            </button>
                            <button
                              type="button"
                              className="btn btn-danger btn-sm"
                              onClick={() => onDeleteHazard(hazard.id)}
                            >
                              <Trash2 size={14} />
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      </div>
    </>
  )
}
