import { useState } from 'react'
import { Plus } from 'lucide-react'
import MissionTable from '../components/MissionTable.jsx'

export default function Missions({
  missions,
  teams,
  settings,
  onAddMission,
  onCycleMissionStatus,
}) {
  const [name, setName] = useState('')
  const [lat, setLat] = useState('30.3248')
  const [lng, setLng] = useState('78.0412')
  const [priority, setPriority] = useState('High')
  const [teamId, setTeamId] = useState(teams[0]?.id ? String(teams[0].id) : '')
  const [error, setError] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    const parsedLat = Number(lat)
    const parsedLng = Number(lng)
    if (!name.trim()) {
      setError('Mission name is required.')
      return
    }
    if (Number.isNaN(parsedLat) || parsedLat < -90 || parsedLat > 90) {
      setError('Destination latitude must be between -90 and 90.')
      return
    }
    if (Number.isNaN(parsedLng) || parsedLng < -180 || parsedLng > 180) {
      setError('Destination longitude must be between -180 and 180.')
      return
    }
    setError('')
    await onAddMission({
      name: name.trim(),
      destination_latitude: parsedLat,
      destination_longitude: parsedLng,
      priority,
      rescue_team_id: teamId ? Number(teamId) : null,
    })
    setName('')
  }

  return (
    <>
      <div className="section-header">
        <div>
          <h2>Missions</h2>
          <p className="section-subtitle">
            Persisted rescue missions in SQLite via /api/missions
          </p>
        </div>
      </div>

      <div className="split-layout">
        <div className="panel">
          <h3 className="panel-title" style={{ marginBottom: '1rem' }}>
            Create Mission
          </h3>
          <form className="form-grid" onSubmit={handleSubmit} noValidate>
            <div className="form-field">
              <label htmlFor="msn-name">Mission Name</label>
              <input
                id="msn-name"
                className="input"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. North Ridge Extraction"
              />
            </div>

            <div className="two-col-grid" style={{ gap: '0.75rem' }}>
              <div className="form-field">
                <label htmlFor="msn-lat">Dest. Latitude</label>
                <input
                  id="msn-lat"
                  className="input"
                  value={lat}
                  onChange={(e) => setLat(e.target.value)}
                />
              </div>
              <div className="form-field">
                <label htmlFor="msn-lng">Dest. Longitude</label>
                <input
                  id="msn-lng"
                  className="input"
                  value={lng}
                  onChange={(e) => setLng(e.target.value)}
                />
              </div>
            </div>

            <div className="two-col-grid" style={{ gap: '0.75rem' }}>
              <div className="form-field">
                <label htmlFor="msn-prio">Priority</label>
                <select
                  id="msn-prio"
                  className="select"
                  value={priority}
                  onChange={(e) => setPriority(e.target.value)}
                >
                  <option value="Critical">Critical</option>
                  <option value="High">High</option>
                  <option value="Medium">Medium</option>
                  <option value="Low">Low</option>
                </select>
              </div>
              <div className="form-field">
                <label htmlFor="msn-team">Assigned Team</label>
                <select
                  id="msn-team"
                  className="select"
                  value={teamId}
                  onChange={(e) => setTeamId(e.target.value)}
                >
                  <option value="">Unassigned</option>
                  {teams.map((t) => (
                    <option key={t.id} value={String(t.id)}>
                      {t.name} (#{t.id})
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {error && <div className="form-error">{error}</div>}

            <button type="submit" className="btn btn-primary">
              <Plus size={16} />
              Create Mission
            </button>
          </form>
        </div>

        <div className="panel">
          <h3 className="panel-title" style={{ marginBottom: '0.85rem' }}>
            Mission Queue ({missions.length})
          </h3>
          <MissionTable
            missions={missions}
            teams={teams}
            compact={settings.compactTables}
            onCycleStatus={onCycleMissionStatus}
          />
        </div>
      </div>
    </>
  )
}
