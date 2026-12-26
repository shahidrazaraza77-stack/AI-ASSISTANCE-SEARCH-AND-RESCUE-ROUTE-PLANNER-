import { useEffect } from 'react'
import L from 'leaflet'
import {
  Circle,
  CircleMarker,
  MapContainer,
  Polyline,
  Popup,
  ScaleControl,
  TileLayer,
  ZoomControl,
  useMap,
  useMapEvents,
} from 'react-leaflet'

const TILE_LAYERS = {
  standard: {
    url: 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
    attribution: '&copy; OpenStreetMap contributors',
  },
  topo: {
    url: 'https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png',
    attribution: '&copy; OpenStreetMap contributors, SRTM | OpenTopoMap',
  },
}

function MapClickHandler({ interactionMode, onMapClick }) {
  useMapEvents({
    click(e) {
      if (interactionMode !== 'view' && onMapClick) {
        onMapClick({
          lat: Number(e.latlng.lat.toFixed(5)),
          lng: Number(e.latlng.lng.toFixed(5)),
        })
      }
    },
  })
  return null
}

function FitBoundsToRoute({ positions }) {
  const map = useMap()
  useEffect(() => {
    if (positions && positions.length > 1) {
      const bounds = L.latLngBounds(positions)
      if (bounds.isValid()) {
        map.fitBounds(bounds, { padding: [44, 44], maxZoom: 17 })
      }
    }
  }, [map, positions])
  return null
}

export default function MapView({
  rescueTeam = null,
  teams = [],
  destination = null,
  victims = [],
  obstacles = [],
  hazards = [],
  hazardEvents = [],
  activeRoutePath = null,
  comparisonRoutePath = null,
  snappedStart = null,
  snappedGoal = null,
  zoom = 14,
  mapStyle = 'standard',
  showHazardRadius = true,
  showClearedHazards = false,
  interactionMode = 'view',
  selectedMarker = null,
  onMapClick,
  onSelectMarker,
  height = 500,
}) {
  const tile = TILE_LAYERS[mapStyle] || TILE_LAYERS.standard
  const teamList = teams.length > 0 ? teams : rescueTeam ? [rescueTeam] : []
  const primaryTeam = rescueTeam || teamList[0] || null
  const center = primaryTeam
    ? [primaryTeam.latitude, primaryTeam.longitude]
    : [30.3165, 78.0322]

  const visibleObstacles = showClearedHazards
    ? obstacles
    : obstacles.filter((o) => o.is_active)
  const visibleHazards = showClearedHazards
    ? hazards
    : hazards.filter((h) => h.is_active)

  return (
    <div
      className={`map-container-wrap ${
        interactionMode !== 'view' ? 'map-crosshair' : ''
      }`}
      style={{ height: `${height}px` }}
    >
      <MapContainer
        center={center}
        zoom={zoom}
        zoomControl={false}
        style={{ height: '100%', width: '100%' }}
      >
        <TileLayer url={tile.url} attribution={tile.attribution} />
        <ZoomControl position="topright" />
        <ScaleControl position="bottomleft" />
        <MapClickHandler
          interactionMode={interactionMode}
          onMapClick={onMapClick}
        />
        <FitBoundsToRoute positions={activeRoutePath} />

        {/* Calculated Route Polylines */}
        {comparisonRoutePath && comparisonRoutePath.length > 1 && (
          <Polyline
            positions={comparisonRoutePath}
            pathOptions={{
              color: '#f59e0b',
              weight: 4,
              dashArray: '8 6',
              opacity: 0.9,
            }}
          />
        )}

        {activeRoutePath && activeRoutePath.length > 1 && (
          <Polyline
            positions={activeRoutePath}
            pathOptions={{
              color: '#06b6d4',
              weight: 5,
              opacity: 0.95,
            }}
          />
        )}

        {/* Snapped Road Node Indicators */}
        {snappedStart && (
          <CircleMarker
            center={snappedStart}
            radius={6}
            pathOptions={{
              color: '#22d3ee',
              fillColor: '#0891b2',
              fillOpacity: 0.9,
              weight: 2,
            }}
          >
            <Popup>
              <strong>Snapped Road Start Node</strong>
              <br />
              {snappedStart[0].toFixed(5)}, {snappedStart[1].toFixed(5)}
            </Popup>
          </CircleMarker>
        )}

        {snappedGoal && (
          <CircleMarker
            center={snappedGoal}
            radius={6}
            pathOptions={{
              color: '#34d399',
              fillColor: '#059669',
              fillOpacity: 0.9,
              weight: 2,
            }}
          >
            <Popup>
              <strong>Snapped Road Destination Node</strong>
              <br />
              {snappedGoal[0].toFixed(5)}, {snappedGoal[1].toFixed(5)}
            </Popup>
          </CircleMarker>
        )}

        {/* Rescue Team Markers (Blue) */}
        {teamList.map((team) => {
          const isSelected =
            selectedMarker?.kind === 'team' && selectedMarker?.id === team.id
          const isAvail = team.status === 'Available'
          return (
            <CircleMarker
              key={`team-${team.id}`}
              center={[team.latitude, team.longitude]}
              radius={isSelected ? 12 : 10}
              pathOptions={{
                color: isAvail ? '#93c5fd' : '#cbd5e1',
                fillColor: isAvail ? '#3b82f6' : '#475569',
                fillOpacity: 0.92,
                weight: isSelected ? 4 : 3,
              }}
              eventHandlers={{
                click: () => onSelectMarker?.({ kind: 'team', id: team.id }),
              }}
            >
              <Popup>
                <strong>{team.name}</strong> (Team #{team.id})
                <br />
                Type: {team.team_type || 'General Rescue'} • Members:{' '}
                {team.member_count || 4}
                <br />
                Status: {team.status}
                {team.team_leader && (
                  <>
                    <br />
                    Leader: {team.team_leader}
                  </>
                )}
                <br />
                Coords: {team.latitude.toFixed(5)}, {team.longitude.toFixed(5)}
              </Popup>
            </CircleMarker>
          )
        })}

        {/* Safe Destination Marker (Emerald Green) */}
        {destination && (
          <CircleMarker
            center={[destination.lat, destination.lng]}
            radius={selectedMarker?.kind === 'destination' ? 11 : 9}
            pathOptions={{
              color: '#86efac',
              fillColor: '#10b981',
              fillOpacity: 0.92,
              weight: selectedMarker?.kind === 'destination' ? 4 : 2.5,
            }}
            eventHandlers={{
              click: () =>
                onSelectMarker?.({ kind: 'destination', id: 'DESTINATION' }),
            }}
          >
            <Popup>
              <strong>Selected Destination</strong>
              <br />
              {destination.label}
              <br />
              Coords: {destination.lat.toFixed(5)}, {destination.lng.toFixed(5)}
            </Popup>
          </CircleMarker>
        )}

        {/* Victim Markers (Red = Pending/In Progress, Green = Rescued) */}
        {victims.map((victim) => {
          const isRescued = victim.status === 'Rescued'
          const isSelected =
            selectedMarker?.kind === 'victim' && selectedMarker?.id === victim.id
          return (
            <CircleMarker
              key={`vic-${victim.id}`}
              center={[victim.latitude, victim.longitude]}
              radius={isSelected ? 10 : 8}
              pathOptions={{
                color: isRescued ? '#4ade80' : '#fca5a5',
                fillColor: isRescued ? '#22c55e' : '#ef4444',
                fillOpacity: 0.92,
                weight: isSelected ? 3.5 : 2,
              }}
              eventHandlers={{
                click: () => onSelectMarker?.({ kind: 'victim', id: victim.id }),
              }}
            >
              <Popup>
                <strong>{victim.identifier}</strong> (#{victim.id})
                <br />
                Priority: {victim.priority} • Status: {victim.status}
                <br />
                Coords: {victim.latitude.toFixed(5)}, {victim.longitude.toFixed(5)}
              </Popup>
            </CircleMarker>
          )
        })}

        {/* Obstacles (Dark Red) */}
        {visibleObstacles.map((obs) => {
          const isSelected =
            selectedMarker?.kind === 'obstacle' && selectedMarker?.id === obs.id
          const color = obs.is_active ? '#b91c1c' : '#64748b'
          return (
            <CircleMarker
              key={`obs-${obs.id}`}
              center={[obs.latitude, obs.longitude]}
              radius={isSelected ? 9 : 7}
              pathOptions={{
                color: '#fecaca',
                fillColor: color,
                fillOpacity: obs.is_active ? 0.95 : 0.55,
                weight: isSelected ? 3.5 : 2,
              }}
              eventHandlers={{
                click: () => onSelectMarker?.({ kind: 'obstacle', id: obs.id }),
              }}
            >
              <Popup>
                <strong>{obs.obstacle_type}</strong> (Obstacle #{obs.id})
                <br />
                Status: {obs.is_active ? 'Active' : 'Cleared'}
                <br />
                Coords: {obs.latitude.toFixed(5)}, {obs.longitude.toFixed(5)}
              </Popup>
            </CircleMarker>
          )
        })}

        {/* Hazard Zones (Orange) */}
        {visibleHazards.map((hazard) => {
          const isSelected =
            selectedMarker?.kind === 'hazard' && selectedMarker?.id === hazard.id
          const color = hazard.is_active ? '#f97316' : '#64748b'
          return (
            <div key={`haz-${hazard.id}`}>
              {showHazardRadius && (
                <Circle
                  center={[hazard.latitude, hazard.longitude]}
                  radius={hazard.radius || 180}
                  pathOptions={{
                    color,
                    fillColor: color,
                    fillOpacity: hazard.is_active ? 0.2 : 0.08,
                    dashArray: hazard.is_active ? undefined : '6 4',
                    weight: isSelected ? 2.5 : 1.5,
                  }}
                />
              )}
              <CircleMarker
                center={[hazard.latitude, hazard.longitude]}
                radius={isSelected ? 9 : 7}
                pathOptions={{
                  color: '#fed7aa',
                  fillColor: color,
                  fillOpacity: hazard.is_active ? 0.95 : 0.55,
                  weight: isSelected ? 3.5 : 2,
                }}
                eventHandlers={{
                  click: () => onSelectMarker?.({ kind: 'hazard', id: hazard.id }),
                }}
              >
                <Popup>
                  <strong>{hazard.hazard_type}</strong> (Hazard #{hazard.id})
                  <br />
                  Severity: {hazard.severity} • Radius: {hazard.radius}m
                  <br />
                  Status: {hazard.is_active ? 'Active' : 'Cleared'}
                </Popup>
              </CircleMarker>
            </div>
          )
        })}
        {/* Automated Disaster HazardEvents (Yellow=OBSERVED, Orange=POTENTIALLY AFFECTED, DarkRed=CONFIRMED BLOCKED) */}
        {hazardEvents.map((ev) => {
          const evColor =
            ev.status === 'CONFIRMED BLOCKED'
              ? '#991b1b'
              : ev.status === 'POTENTIALLY AFFECTED'
                ? '#f97316'
                : '#eab308'
          return (
            <div key={`hev-${ev.id}`}>
              {showHazardRadius && (
                <Circle
                  center={[ev.latitude, ev.longitude]}
                  radius={ev.radius_m || 300}
                  pathOptions={{
                    color: evColor,
                    fillColor: evColor,
                    fillOpacity: 0.16,
                    weight: 1.5,
                    dashArray: ev.status === 'OBSERVED' ? '4 4' : undefined,
                  }}
                />
              )}
              <CircleMarker
                center={[ev.latitude, ev.longitude]}
                radius={7}
                pathOptions={{
                  color: '#fef08a',
                  fillColor: evColor,
                  fillOpacity: 0.9,
                  weight: 2,
                }}
              >
                <Popup>
                  <strong>{ev.hazard_type.toUpperCase()}</strong> ({ev.status})
                  <br />
                  Source: {ev.source_name} • Severity: {ev.severity}
                  <br />
                  Observed: {new Date(ev.observed_at).toLocaleString()}
                </Popup>
              </CircleMarker>
            </div>
          )
        })}
      </MapContainer>
    </div>
  )
}
