import { useState } from 'react'
import { Plus } from 'lucide-react'
import VictimTable from '../components/VictimTable.jsx'

export default function Victims({
  victims,
  settings,
  onAddVictim,
  onToggleRescued,
  onDeleteVictim,
}) {
  const [filter, setFilter] = useState('All')
  const [identifier, setIdentifier] = useState('')
  const [lat, setLat] = useState('30.3210')
  const [lng, setLng] = useState('78.0355')
  const [priority, setPriority] = useState('High')
  const [error, setError] = useState('')

  const filteredVictims =
    filter === 'All' ? victims : victims.filter((v) => v.status === filter)

  const handleAdd = async (e) => {
    e.preventDefault()
    const parsedLat = Number(lat)
    const parsedLng = Number(lng)
    if (!identifier.trim()) {
      setError('Victim identifier is required.')
      return
    }
    if (Number.isNaN(parsedLat) || parsedLat < -90 || parsedLat > 90) {
      setError('Latitude must be between -90 and 90.')
      return
    }
    if (Number.isNaN(parsedLng) || parsedLng < -180 || parsedLng > 180) {
      setError('Longitude must be between -180 and 180.')
      return
    }
    setError('')
    await onAddVictim({
      identifier: identifier.trim(),
      latitude: parsedLat,
      longitude: parsedLng,
      priority,
    })
    setIdentifier('')
  }

  return (
    <>
      <div className="section-header">
        <div>
          <h2>Victims Registry</h2>
          <p className="section-subtitle">
            Persisted in SQLite via FastAPI /api/victims
          </p>
        </div>
        <select
          className="select"
          style={{ width: 'auto' }}
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          aria-label="Filter victims by status"
        >
          <option value="All">All Statuses</option>
          <option value="Pending">Pending</option>
          <option value="In Progress">In Progress</option>
          <option value="Rescued">Rescued</option>
        </select>
      </div>

      <div className="split-layout">
        <div className="panel">
          <h3 className="panel-title" style={{ marginBottom: '1rem' }}>
            Register Victim
          </h3>
          <form className="form-grid" onSubmit={handleAdd} noValidate>
            <div className="form-field">
              <label htmlFor="vic-label">Identifier / Sector</label>
              <input
                id="vic-label"
                className="input"
                value={identifier}
                onChange={(e) => setIdentifier(e.target.value)}
                placeholder="e.g. Sector E - Community Center"
              />
            </div>

            <div className="two-col-grid" style={{ gap: '0.75rem' }}>
              <div className="form-field">
                <label htmlFor="vic-lat">Latitude</label>
                <input
                  id="vic-lat"
                  className="input"
                  value={lat}
                  onChange={(e) => setLat(e.target.value)}
                />
              </div>
              <div className="form-field">
                <label htmlFor="vic-lng">Longitude</label>
                <input
                  id="vic-lng"
                  className="input"
                  value={lng}
                  onChange={(e) => setLng(e.target.value)}
                />
              </div>
            </div>

            <div className="form-field">
              <label htmlFor="vic-priority">Priority</label>
              <select
                id="vic-priority"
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

            {error && <div className="form-error">{error}</div>}

            <button type="submit" className="btn btn-primary">
              <Plus size={16} />
              Add Victim Record
            </button>
          </form>
        </div>

        <div className="panel">
          <h3 className="panel-title" style={{ marginBottom: '0.85rem' }}>
            Registered Victims ({filteredVictims.length})
          </h3>
          <VictimTable
            victims={filteredVictims}
            compact={settings.compactTables}
            onToggleRescued={onToggleRescued}
            onDelete={onDeleteVictim}
          />
        </div>
      </div>
    </>
  )
}
