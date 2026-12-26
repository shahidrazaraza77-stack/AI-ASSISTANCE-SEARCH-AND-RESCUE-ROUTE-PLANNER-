import { useState } from 'react'
import {
  AlertTriangle,
  Crosshair,
  Eye,
  Flame,
  MapPin,
  RefreshCw,
  UserPlus,
} from 'lucide-react'
import MapInfoPanel from '../components/MapInfoPanel.jsx'
import MapView from '../components/MapView.jsx'
import { HAZARD_ZONE_TYPES, OBSTACLE_TYPES } from '../services/demoData.js'

const INTERACTION_MODES = [
  { id: 'view', label: 'View Mode', icon: Eye, hint: 'Click any marker to inspect or edit its database record.' },
  { id: 'team', label: 'Set Rescue Team', icon: Crosshair, hint: 'Click the map to create or move the active Rescue Team staging point.' },
  { id: 'victim', label: 'Add Victim', icon: UserPlus, hint: 'Click the map to persist a new victim location.' },
  { id: 'obstacle', label: 'Add Obstacle', icon: AlertTriangle, hint: 'Click the map to persist a blocked obstacle.' },
  { id: 'hazard', label: 'Add Hazard Zone', icon: Flame, hint: 'Click the map to persist a simulated hazard zone.' },
  { id: 'destination', label: 'Select Destination', icon: MapPin, hint: 'Click the map to set the target destination for route planning.' },
]

export default function RescueMap({
  rescueTeam,
  teams = [],
  destination,
  victims,
  obstacles,
  hazards,
  hazardEvents = [],
  activeRoute,
  comparisonRoute,
  settings,
  onSetTeamLocation,
  onSetDestination,
  onClearDestination,
  onAddVictim,
  onUpdateVictim,
  onToggleRescued,
  onDeleteVictim,
  onAddObstacle,
  onToggleObstacle,
  onDeleteObstacle,
  onAddHazard,
  onUpdateHazard,
  onToggleHazard,
  onDeleteHazard,
  onRerouteActive,
}) {
  const [mapStyle, setMapStyle] = useState(settings.mapStyle)
  const [showRadius, setShowRadius] = useState(settings.showHazardRadius)
  const [showCleared, setShowCleared] = useState(false)
  const [mode, setMode] = useState('view')
  const [selectedMarker, setSelectedMarker] = useState(null)

  const [victimPriority, setVictimPriority] = useState('High')
  const [obstacleType, setObstacleType] = useState(OBSTACLE_TYPES[0])
  const [hazardType, setHazardType] = useState(HAZARD_ZONE_TYPES[0])
  const [hazardSeverity, setHazardSeverity] = useState('High')
  const [hazardRadius, setHazardRadius] = useState(200)

  const activeModeObj = INTERACTION_MODES.find((m) => m.id === mode)

  const handleMapClick = async ({ lat, lng }) => {
    if (mode === 'team') {
      const team = await onSetTeamLocation(lat, lng)
      if (team) setSelectedMarker({ kind: 'team', id: team.id })
    } else if (mode === 'victim') {
      const created = await onAddVictim({
        identifier: `VIC-MAP-${Date.now().toString().slice(-4)}`,
        latitude: lat,
        longitude: lng,
        priority: victimPriority,
      })
      if (created) setSelectedMarker({ kind: 'victim', id: created.id })
    } else if (mode === 'obstacle') {
      const created = await onAddObstacle({
        obstacle_type: obstacleType,
        latitude: lat,
        longitude: lng,
        description: 'Added via map click',
      })
      if (created) setSelectedMarker({ kind: 'obstacle', id: created.id })
    } else if (mode === 'hazard') {
      const created = await onAddHazard({
        hazard_type: hazardType,
        latitude: lat,
        longitude: lng,
        severity: hazardSeverity,
        radius: hazardRadius,
        description: 'Manually entered simulated hazard',
      })
      if (created) setSelectedMarker({ kind: 'hazard', id: created.id })
    } else if (mode === 'destination') {
      onSetDestination({
        lat,
        lng,
        label: `Map Target (${lat.toFixed(4)}, ${lng.toFixed(4)})`,
      })
      setSelectedMarker({ kind: 'destination', id: 'DESTINATION' })
    }
  }

  return (
    <>
      <div className="section-header">
        <div>
          <h2>Live Rescue Map (Database-Backed)</h2>
          <p className="section-subtitle">
            Map markers persist in SQLite; grid routes are discrete spatial approximations
          </p>
        </div>

        <div style={{ display: 'flex', gap: '0.65rem', alignItems: 'center', flexWrap: 'wrap' }}>
          {activeRoute && (
            <button
              type="button"
              className="btn btn-primary btn-sm"
              onClick={onRerouteActive}
            >
              <RefreshCw size={14} />
              Reroute Active Path
            </button>
          )}
          <label style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', fontSize: '0.82rem' }}>
            <input
              type="checkbox"
              checked={showRadius}
              onChange={(e) => setShowRadius(e.target.checked)}
            />
            Hazard Radii
          </label>
          <label style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', fontSize: '0.82rem' }}>
            <input
              type="checkbox"
              checked={showCleared}
              onChange={(e) => setShowCleared(e.target.checked)}
            />
            Show Cleared
          </label>
          <select
            className="select"
            style={{ width: 'auto' }}
            value={mapStyle}
            onChange={(e) => setMapStyle(e.target.value)}
            aria-label="Map tile layer"
          >
            <option value="standard">OpenStreetMap</option>
            <option value="topo">OpenTopoMap</option>
          </select>
        </div>
      </div>

      {/* Mode Selector Toolbar */}
      <div className="panel" style={{ padding: '0.9rem 1.1rem', display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
        <div className="mode-toolbar" role="toolbar" aria-label="Map Interaction Modes">
          {INTERACTION_MODES.map((item) => {
            const Icon = item.icon
            return (
              <button
                key={item.id}
                type="button"
                className={`mode-btn ${mode === item.id ? 'active' : ''}`}
                onClick={() => setMode(item.id)}
              >
                <Icon size={15} />
                <span>{item.label}</span>
              </button>
            )
          })}
        </div>

        <div className="mode-banner">
          <span>
            <strong>Active Mode: {activeModeObj?.label}</strong> — {activeModeObj?.hint}
          </span>
          {mode === 'victim' && (
            <label style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
              Priority:
              <select
                className="select"
                style={{ width: 'auto', padding: '0.25rem 0.5rem' }}
                value={victimPriority}
                onChange={(e) => setVictimPriority(e.target.value)}
              >
                <option value="Critical">Critical</option>
                <option value="High">High</option>
                <option value="Medium">Medium</option>
                <option value="Low">Low</option>
              </select>
            </label>
          )}
          {(mode === 'obstacle' || mode === 'hazard') && (
            <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', alignItems: 'center' }}>
              <select
                className="select"
                style={{ width: 'auto', padding: '0.25rem 0.5rem' }}
                value={mode === 'obstacle' ? obstacleType : hazardType}
                onChange={(e) =>
                  mode === 'obstacle'
                    ? setObstacleType(e.target.value)
                    : setHazardType(e.target.value)
                }
              >
                {(mode === 'obstacle' ? OBSTACLE_TYPES : HAZARD_ZONE_TYPES).map((t) => (
                  <option key={t} value={t}>{t}</option>
                ))}
              </select>
              {mode === 'hazard' && (
                <>
                  <select
                    className="select"
                    style={{ width: 'auto', padding: '0.25rem 0.5rem' }}
                    value={hazardSeverity}
                    onChange={(e) => setHazardSeverity(e.target.value)}
                  >
                    <option value="Critical">Critical</option>
                    <option value="High">High</option>
                    <option value="Medium">Medium</option>
                    <option value="Low">Low</option>
                  </select>
                  <input
                    type="number"
                    min="20"
                    max="50000"
                    className="input"
                    style={{ width: '80px', padding: '0.25rem 0.45rem' }}
                    value={hazardRadius}
                    onChange={(e) => setHazardRadius(Number(e.target.value) || 180)}
                  />
                </>
              )}
            </div>
          )}
        </div>
      </div>

      {activeRoute && (
        <div className="panel" style={{ padding: '0.75rem 1rem', display: 'flex', gap: '1.25rem', flexWrap: 'wrap', fontSize: '0.84rem' }}>
          <span><strong>Active Route:</strong> {activeRoute.algorithm?.toUpperCase()} ({activeRoute.strategy})</span>
          {activeRoute.distance_m !== undefined ? (
            <span><strong>Distance:</strong> {activeRoute.distance_m.toFixed(1)} m</span>
          ) : (
            <span><strong>Steps:</strong> {activeRoute.path_length}</span>
          )}
          <span><strong>Risk Cost:</strong> {activeRoute.risk_cost}</span>
          <span><strong>Total Cost:</strong> {activeRoute.total_cost}</span>
          <span><strong>Explored:</strong> {activeRoute.explored_nodes}</span>
        </div>
      )}

      <div className="map-gis-layout">
        <div className="panel" style={{ display: 'flex', flexDirection: 'column', gap: '0.85rem' }}>
          <div className="map-legend">
            <span><i className="legend-dot" style={{ background: '#3b82f6' }} />Rescue Team</span>
            <span><i className="legend-dot" style={{ background: '#ef4444' }} />Victim (Pending)</span>
            <span><i className="legend-dot" style={{ background: '#22c55e' }} />Victim (Rescued)</span>
            <span><i className="legend-dot" style={{ background: '#10b981' }} />Destination</span>
            <span><i className="legend-dot" style={{ background: '#b91c1c' }} />Obstacle</span>
            <span><i className="legend-dot" style={{ background: '#f97316' }} />Hazard Zone</span>
            <span><i className="legend-dot" style={{ background: '#06b6d4' }} />Active Route</span>
          </div>

          <MapView
            rescueTeam={rescueTeam}
            teams={teams}
            destination={destination}
            victims={victims}
            obstacles={obstacles}
            hazards={hazards}
            hazardEvents={hazardEvents}
            activeRoutePath={activeRoute?.geometry || activeRoute?.geo_path || null}
            comparisonRoutePath={comparisonRoute?.geometry || comparisonRoute?.geo_path || null}
            snappedStart={activeRoute?.snapped_start || null}
            snappedGoal={activeRoute?.snapped_goal || null}
            zoom={settings.defaultZoom}
            mapStyle={mapStyle}
            showHazardRadius={showRadius}
            showClearedHazards={showCleared}
            interactionMode={mode}
            selectedMarker={selectedMarker}
            onMapClick={handleMapClick}
            onSelectMarker={setSelectedMarker}
            height={520}
          />
        </div>

        <MapInfoPanel
          selectedMarker={selectedMarker}
          rescueTeam={rescueTeam}
          teams={teams}
          destination={destination}
          victims={victims}
          obstacles={obstacles}
          hazards={hazards}
          onClearDestination={onClearDestination}
          onSetDestination={onSetDestination}
          onUpdateVictim={onUpdateVictim}
          onToggleRescued={onToggleRescued}
          onDeleteVictim={onDeleteVictim}
          onToggleObstacle={onToggleObstacle}
          onDeleteObstacle={onDeleteObstacle}
          onUpdateHazard={onUpdateHazard}
          onToggleHazard={onToggleHazard}
          onDeleteHazard={onDeleteHazard}
          onClearSelection={() => setSelectedMarker(null)}
        />
      </div>
    </>
  )
}
