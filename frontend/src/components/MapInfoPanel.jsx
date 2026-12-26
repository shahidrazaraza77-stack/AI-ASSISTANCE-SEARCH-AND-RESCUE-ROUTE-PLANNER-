import { useEffect, useState } from 'react'
import { CheckCircle2, MapPin, Save, Trash2 } from 'lucide-react'

export default function MapInfoPanel({
  selectedMarker,
  rescueTeam,
  teams = [],
  destination,
  victims,
  obstacles,
  hazards,
  onClearDestination,
  onSetDestination,
  onUpdateVictim,
  onToggleRescued,
  onDeleteVictim,
  onToggleObstacle,
  onDeleteObstacle,
  onUpdateHazard,
  onToggleHazard,
  onDeleteHazard,
  onClearSelection,
}) {
  const [editLabel, setEditLabel] = useState('')
  const [editPriorityOrSeverity, setEditPriorityOrSeverity] = useState('')
  const [editRadius, setEditRadius] = useState(180)

  const victim =
    selectedMarker?.kind === 'victim'
      ? victims.find((v) => v.id === selectedMarker.id)
      : null
  const obstacle =
    selectedMarker?.kind === 'obstacle'
      ? obstacles.find((o) => o.id === selectedMarker.id)
      : null
  const hazard =
    selectedMarker?.kind === 'hazard'
      ? hazards.find((h) => h.id === selectedMarker.id)
      : null

  useEffect(() => {
    if (victim) {
      setEditLabel(victim.identifier)
      setEditPriorityOrSeverity(victim.priority)
    } else if (hazard) {
      setEditPriorityOrSeverity(hazard.severity)
      setEditRadius(hazard.radius || 180)
    }
  }, [victim, hazard])

  if (!selectedMarker) {
    return (
      <div className="panel">
        <h3 className="panel-title" style={{ marginBottom: '0.6rem' }}>
          Map Information Panel
        </h3>
        <div className="notice-box">
          <p>
            Select any marker on the map to inspect its persisted database
            record, coordinates, status, and actions.
          </p>
        </div>
      </div>
    )
  }

  const selectedTeam =
    selectedMarker?.kind === 'team'
      ? teams.find((t) => t.id === selectedMarker.id) || rescueTeam
      : null

  if (selectedMarker.kind === 'team' && selectedTeam) {
    return (
      <div className="panel">
        <div className="panel-header">
          <h3 className="panel-title">Rescue Team #{selectedTeam.id}</h3>
          <button type="button" className="btn btn-ghost btn-sm" onClick={onClearSelection}>
            Close
          </button>
        </div>
        <div className="form-grid" style={{ fontSize: '0.85rem' }}>
          <div><strong>Name:</strong> {selectedTeam.name}</div>
          <div><strong>Type:</strong> {selectedTeam.team_type || 'General Rescue'}</div>
          <div><strong>Leader:</strong> {selectedTeam.team_leader || '—'}</div>
          <div><strong>Contact:</strong> {selectedTeam.contact_number || '—'}</div>
          <div><strong>Members:</strong> {selectedTeam.member_count || 4}</div>
          <div><strong>Latitude:</strong> {selectedTeam.latitude.toFixed(5)}</div>
          <div><strong>Longitude:</strong> {selectedTeam.longitude.toFixed(5)}</div>
          <div><strong>Status:</strong> <span className="badge badge-active">{selectedTeam.status}</span></div>
        </div>
      </div>
    )
  }

  if (selectedMarker.kind === 'destination' && destination) {
    return (
      <div className="panel">
        <div className="panel-header">
          <h3 className="panel-title">Selected Destination</h3>
          <button type="button" className="btn btn-ghost btn-sm" onClick={onClearSelection}>
            Close
          </button>
        </div>
        <div className="form-grid" style={{ fontSize: '0.85rem' }}>
          <div><strong>Label:</strong> {destination.label}</div>
          <div><strong>Latitude:</strong> {destination.lat.toFixed(5)}</div>
          <div><strong>Longitude:</strong> {destination.lng.toFixed(5)}</div>
          <button type="button" className="btn btn-danger btn-sm" onClick={onClearDestination}>
            <Trash2 size={14} />
            Clear Destination
          </button>
        </div>
      </div>
    )
  }

  if (victim) {
    return (
      <div className="panel">
        <div className="panel-header">
          <h3 className="panel-title">Victim #{victim.id}</h3>
          <button type="button" className="btn btn-ghost btn-sm" onClick={onClearSelection}>
            Close
          </button>
        </div>
        <div className="form-grid" style={{ fontSize: '0.85rem' }}>
          <div><strong>Coords:</strong> {victim.latitude.toFixed(5)}, {victim.longitude.toFixed(5)}</div>
          <div>
            <strong>Status:</strong>{' '}
            <span className={`badge badge-${victim.status.toLowerCase().replace(/\s+/g, '-')}`}>
              {victim.status}
            </span>
          </div>
          <div className="form-field">
            <label htmlFor="info-vic-id">Identifier</label>
            <input
              id="info-vic-id"
              className="input"
              value={editLabel}
              onChange={(e) => setEditLabel(e.target.value)}
            />
          </div>
          <div className="form-field">
            <label htmlFor="info-vic-prio">Priority</label>
            <select
              id="info-vic-prio"
              className="select"
              value={editPriorityOrSeverity}
              onChange={(e) => setEditPriorityOrSeverity(e.target.value)}
            >
              <option value="Critical">Critical</option>
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
            </select>
          </div>
          <button
            type="button"
            className="btn btn-primary btn-sm"
            onClick={() =>
              onUpdateVictim(victim.id, {
                identifier: editLabel.trim() || victim.identifier,
                priority: editPriorityOrSeverity,
              })
            }
          >
            <Save size={14} />
            Save Victim
          </button>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() => onToggleRescued(victim)}
          >
            <CheckCircle2 size={14} />
            {victim.status === 'Rescued' ? 'Reopen Rescue' : 'Mark Rescued'}
          </button>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() =>
              onSetDestination({
                lat: victim.latitude,
                lng: victim.longitude,
                label: `${victim.identifier} (#${victim.id})`,
              })
            }
          >
            <MapPin size={14} />
            Set as Destination
          </button>
          <button
            type="button"
            className="btn btn-danger btn-sm"
            onClick={() => {
              onDeleteVictim(victim.id)
              onClearSelection()
            }}
          >
            <Trash2 size={14} />
            Delete Victim
          </button>
        </div>
      </div>
    )
  }

  if (obstacle) {
    return (
      <div className="panel">
        <div className="panel-header">
          <h3 className="panel-title">Obstacle #{obstacle.id}</h3>
          <button type="button" className="btn btn-ghost btn-sm" onClick={onClearSelection}>
            Close
          </button>
        </div>
        <div className="form-grid" style={{ fontSize: '0.85rem' }}>
          <div><strong>Type:</strong> {obstacle.obstacle_type}</div>
          <div><strong>Coords:</strong> {obstacle.latitude.toFixed(5)}, {obstacle.longitude.toFixed(5)}</div>
          <div>
            <strong>Status:</strong>{' '}
            <span className={`badge ${obstacle.is_active ? 'badge-critical' : 'badge-low'}`}>
              {obstacle.is_active ? 'Active' : 'Cleared'}
            </span>
          </div>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() => onToggleObstacle(obstacle)}
          >
            {obstacle.is_active ? 'Mark Cleared' : 'Reactivate'}
          </button>
          <button
            type="button"
            className="btn btn-danger btn-sm"
            onClick={() => {
              onDeleteObstacle(obstacle.id)
              onClearSelection()
            }}
          >
            <Trash2 size={14} />
            Delete Obstacle
          </button>
        </div>
      </div>
    )
  }

  if (hazard) {
    return (
      <div className="panel">
        <div className="panel-header">
          <h3 className="panel-title">Hazard Zone #{hazard.id}</h3>
          <button type="button" className="btn btn-ghost btn-sm" onClick={onClearSelection}>
            Close
          </button>
        </div>
        <div className="form-grid" style={{ fontSize: '0.85rem' }}>
          <div><strong>Type:</strong> {hazard.hazard_type}</div>
          <div><strong>Coords:</strong> {hazard.latitude.toFixed(5)}, {hazard.longitude.toFixed(5)}</div>
          <div>
            <strong>Status:</strong>{' '}
            <span className={`badge ${hazard.is_active ? 'badge-critical' : 'badge-low'}`}>
              {hazard.is_active ? 'Active' : 'Cleared'}
            </span>
          </div>
          <div className="form-field">
            <label htmlFor="info-haz-sev">Severity</label>
            <select
              id="info-haz-sev"
              className="select"
              value={editPriorityOrSeverity}
              onChange={(e) => setEditPriorityOrSeverity(e.target.value)}
            >
              <option value="Critical">Critical</option>
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
            </select>
          </div>
          <div className="form-field">
            <label htmlFor="info-haz-rad">Radius (meters)</label>
            <input
              id="info-haz-rad"
              type="number"
              min="20"
              max="50000"
              className="input"
              value={editRadius}
              onChange={(e) => setEditRadius(Number(e.target.value))}
            />
          </div>
          <button
            type="button"
            className="btn btn-primary btn-sm"
            onClick={() =>
              onUpdateHazard(hazard.id, {
                severity: editPriorityOrSeverity,
                radius: Math.max(20, editRadius || 180),
              })
            }
          >
            <Save size={14} />
            Save Hazard
          </button>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() => onToggleHazard(hazard)}
          >
            {hazard.is_active ? 'Mark Cleared' : 'Reactivate'}
          </button>
          <button
            type="button"
            className="btn btn-danger btn-sm"
            onClick={() => {
              onDeleteHazard(hazard.id)
              onClearSelection()
            }}
          >
            <Trash2 size={14} />
            Delete Hazard
          </button>
        </div>
      </div>
    )
  }

  return null
}
