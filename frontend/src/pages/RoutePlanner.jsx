import { useEffect, useRef, useState } from 'react'
import { Database, Download, GitCompare, Navigation, RefreshCw, Route, Users } from 'lucide-react'
import MapView from '../components/MapView.jsx'
import {
  compareIndiaRoutes,
  compareRoadRoutes,
  compareRoutes,
  planIndiaRoute,
  planMultiVictim,
  planRoadRoute,
  planRoute,
  reroutePath,
  rerouteRoadRoute,
  validateRouteCoverage,
} from '../services/api.js'
import { buildRoutingGrid, geoToGridCell } from '../utils/geoGrid.js'

export default function RoutePlanner({
  rescueTeam,
  teams = [],
  destination,
  victims,
  obstacles,
  hazards,
  activeRoute,
  comparisonRoute,
  roadStatus,
  indiaStatus,
  indiaRegions = [],
  settings,
  onDownloadRoadNetwork,
  onExtractIndiaRegion,
  onRouteComputed,
  onRefreshHistory,
  onSaveMission,
}) {
  const [engine, setEngine] = useState('india')
  const [selectedTeamId, setSelectedTeamId] = useState('')
  const [allowTeamOverride, setAllowTeamOverride] = useState(false)
  const [missionSavedMsg, setMissionSavedMsg] = useState('')
  const [selectedRegionId, setSelectedRegionId] = useState('')
  const [extractRadiusKm, setExtractRadiusKm] = useState(2.0)
  const [planningMode, setPlanningMode] = useState('single')
  const [selectedVictimId, setSelectedVictimId] = useState(
    victims[0]?.id ? String(victims[0].id) : '',
  )
  const [multiVictimIds, setMultiVictimIds] = useState([])
  const [orderingStrategy, setOrderingStrategy] = useState('nearest_neighbor')
  const [returnToBase, setReturnToBase] = useState(false)
  const [strategy, setStrategy] = useState(settings.defaultStrategy)
  const [algorithm, setAlgorithm] = useState(settings.defaultAlgorithm)
  const [movementMode, setMovementMode] = useState('8')
  const [allowHazards, setAllowHazards] = useState(true)
  const [maxSnapMeters, setMaxSnapMeters] = useState(500)
  const [loading, setLoading] = useState(false)
  const [downloading, setDownloading] = useState(false)
  const [extractMessage, setExtractMessage] = useState('')
  const [downloadMessage, setDownloadMessage] = useState('')
  const [validation, setValidation] = useState(null)
  const [validating, setValidating] = useState(false)
  const [error, setError] = useState('')
  const autoExtractAttemptedRef = useRef('')
  const [compareSummary, setCompareSummary] = useState(null)
  const [multiSummary, setMultiSummary] = useState(null)
  const [rerouteSummary, setRerouteSummary] = useState(null)

  const isIndia = engine === 'india'
  const isRoad = engine === 'road'
  const isStreetEngine = isIndia || isRoad

  const selectableTeams = allowTeamOverride
    ? teams
    : teams.filter((t) => t.status === 'Available')

  const activeSelectedTeam =
    selectableTeams.find((t) => String(t.id) === selectedTeamId) ||
    selectableTeams[0] ||
    (allowTeamOverride ? rescueTeam : null)

  const toggleMultiVictim = (id) => {
    setMultiVictimIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id],
    )
  }

  const resolveSingleTarget = () => {
    if (destination) {
      return { lat: destination.lat, lng: destination.lng, label: destination.label }
    }
    const v = victims.find((item) => String(item.id) === selectedVictimId)
    if (v) {
      return { lat: v.latitude, lng: v.longitude, label: v.identifier }
    }
    return null
  }

  useEffect(() => {
    if (!selectedVictimId && victims.length > 0) {
      setSelectedVictimId(String(victims[0].id))
    }
  }, [victims, selectedVictimId])

  useEffect(() => {
    const target = resolveSingleTarget()
    if (!activeSelectedTeam || !target) {
      setValidation(null)
      return
    }
    let cancelled = false
    setValidating(true)
    validateRouteCoverage({
      routing_engine: engine,
      start_lat: activeSelectedTeam.latitude,
      start_lng: activeSelectedTeam.longitude,
      goal_lat: target.lat,
      goal_lng: target.lng,
      max_snap_distance_m: Number(maxSnapMeters) || 500,
      region_id: isIndia && selectedRegionId ? selectedRegionId : null,
      grid_size: 24,
    })
      .then((res) => {
        if (!cancelled) setValidation(res)
      })
      .catch(() => {
        if (!cancelled) setValidation(null)
      })
      .finally(() => {
        if (!cancelled) setValidating(false)
      })
    return () => {
      cancelled = true
    }
  }, [
    engine,
    activeSelectedTeam?.id,
    activeSelectedTeam?.latitude,
    activeSelectedTeam?.longitude,
    selectedVictimId,
    destination?.lat,
    destination?.lng,
    maxSnapMeters,
    selectedRegionId,
    roadStatus?.loaded,
    roadStatus?.node_count,
    indiaRegions.length,
    victims.length,
  ])

  const buildCoveringBounds = () => {
    const target = resolveSingleTarget()
    const bufferKm = Math.max(0.5, Number(extractRadiusKm) || 1.5)
    if (activeSelectedTeam && target) {
      return {
        start_lat: activeSelectedTeam.latitude,
        start_lng: activeSelectedTeam.longitude,
        goal_lat: target.lat,
        goal_lng: target.lng,
        buffer_km: bufferKm,
      }
    }
    if (activeSelectedTeam) {
      return {
        center_lat: activeSelectedTeam.latitude,
        center_lng: activeSelectedTeam.longitude,
        radius_km: bufferKm,
      }
    }
    return { center_lat: 30.31875, center_lng: 78.03385, radius_km: bufferKm }
  }

  const handleDownloadClick = async () => {
    setError('')
    setDownloadMessage('Downloading OpenStreetMap road network covering both endpoints...')
    setDownloading(true)
    try {
      const status = await onDownloadRoadNetwork(buildCoveringBounds())
      setDownloadMessage(
        `Downloaded ${status.node_count} nodes, ${status.edge_count} directed edges (${status.network_type}).`,
      )
    } catch (err) {
      setDownloadMessage('')
      setError(err.message || 'Failed to download OpenStreetMap road network.')
    } finally {
      setDownloading(false)
    }
  }

  const handleExtractIndiaClick = async () => {
    setError('')
    setExtractMessage('Streaming region from india-latest.osm.pbf (may take 15-40s on first scan)...')
    setDownloading(true)
    try {
      const boundsOrCenter = buildCoveringBounds()
      const res = await onExtractIndiaRegion(boundsOrCenter)
      setSelectedRegionId(res.region_id)
      setExtractMessage(
        `Extracted ${res.node_count} nodes, ${res.edge_count} edges in ${res.extraction_time_s}s (cached).`,
      )
    } catch (err) {
      setExtractMessage('')
      setError(err.message || 'Regional PBF extraction failed.')
    } finally {
      setDownloading(false)
    }
  }

  useEffect(() => {
    const target = resolveSingleTarget()
    if (
      !isIndia ||
      selectedRegionId !== '' ||
      !indiaStatus?.pbf_available ||
      downloading ||
      validating ||
      !activeSelectedTeam ||
      !target ||
      validation?.error_code !== 'NO_COVERING_REGION'
    ) {
      return
    }
    const pairKey = `${activeSelectedTeam.latitude.toFixed(5)},${activeSelectedTeam.longitude.toFixed(5)}->${target.lat.toFixed(5)},${target.lng.toFixed(5)}`
    if (autoExtractAttemptedRef.current === pairKey) {
      return
    }
    autoExtractAttemptedRef.current = pairKey
    handleExtractIndiaClick()
  }, [
    isIndia,
    selectedRegionId,
    indiaStatus?.pbf_available,
    downloading,
    validating,
    validation?.error_code,
    activeSelectedTeam?.latitude,
    activeSelectedTeam?.longitude,
    selectedVictimId,
    destination?.lat,
    destination?.lng,
  ])

  const buildRoadObstaclesAndHazards = () => ({
    obstacles: obstacles
      .filter((o) => o.is_active)
      .map((o) => ({ latitude: o.latitude, longitude: o.longitude, radius_m: 35 })),
    hazards: hazards
      .filter((h) => h.is_active)
      .map((h) => ({
        latitude: h.latitude,
        longitude: h.longitude,
        radius_m: h.radius || 150,
        severity: h.severity,
      })),
  })

  const handlePlan = async (e) => {
    e.preventDefault()
    if (!activeSelectedTeam) {
      setError('No available Rescue Team selected. Register a team or enable manual override.')
      return
    }
    setError('')
    setMissionSavedMsg('')
    setCompareSummary(null)
    setRerouteSummary(null)
    setLoading(true)

    try {
      if (isStreetEngine) {
        const target = resolveSingleTarget()
        if (!target) {
          setError('Select a victim or set a destination on the map.')
          setLoading(false)
          return
        }
        const { obstacles: obsList, hazards: hazList } = buildRoadObstaclesAndHazards()
        const payload = {
          start_lat: activeSelectedTeam.latitude,
          start_lng: activeSelectedTeam.longitude,
          goal_lat: target.lat,
          goal_lng: target.lng,
          algorithm,
          strategy,
          allow_hazards: allowHazards,
          max_snap_distance_m: Number(maxSnapMeters) || 500,
          obstacles: obsList,
          hazards: hazList,
          persist: true,
        }
        const result = isIndia
          ? await planIndiaRoute({
              ...payload,
              region_id: selectedRegionId || null,
            })
          : await planRoadRoute(payload)
        setMultiSummary(null)
        onRouteComputed(result, null)
        await onRefreshHistory()
      } else if (planningMode === 'single') {
        const target = resolveSingleTarget()
        if (!target) {
          setError('Select a victim or set a destination on the map.')
          setLoading(false)
          return
        }
        const { grid, risk_matrix, geo_bounds, start, gridSize } = buildRoutingGrid({
          team: activeSelectedTeam,
          victims,
          obstacles,
          hazards,
          destination: target,
        })
        const goal = geoToGridCell(target.lat, target.lng, geo_bounds, gridSize)
        const result = await planRoute({
          grid,
          risk_matrix,
          start,
          goal,
          algorithm,
          movement_mode: movementMode,
          strategy,
          allow_hazards: allowHazards,
          geo_bounds,
          persist: true,
        })
        setMultiSummary(null)
        onRouteComputed(result, null)
        await onRefreshHistory()
      } else {
        const chosen = victims.filter((v) => multiVictimIds.includes(v.id))
        if (chosen.length === 0) {
          setError('Select at least one victim for multi-victim planning.')
          setLoading(false)
          return
        }
        const { grid, risk_matrix, geo_bounds, start, gridSize } = buildRoutingGrid({
          team: activeSelectedTeam,
          victims: chosen,
          obstacles,
          hazards,
        })
        const mvResult = await planMultiVictim({
          grid,
          risk_matrix,
          start,
          victims: chosen.map((v) => ({
            id: String(v.id),
            label: v.identifier,
            coord: geoToGridCell(v.latitude, v.longitude, geo_bounds, gridSize),
            priority: v.priority,
          })),
          return_to_base: returnToBase,
          algorithm,
          movement_mode: movementMode,
          strategy,
          ordering_strategy: orderingStrategy,
          allow_hazards: allowHazards,
          geo_bounds,
          persist: true,
        })
        setMultiSummary(mvResult)
        onRouteComputed(
          {
            algorithm: mvResult.algorithm,
            strategy: mvResult.strategy,
            path: mvResult.combined_path,
            geo_path: mvResult.combined_geo_path,
            movement_cost: mvResult.total_movement_cost,
            risk_cost: mvResult.total_risk_cost,
            total_cost: mvResult.total_cost,
            path_length: mvResult.total_path_length,
            explored_nodes: mvResult.total_explored_nodes,
            start,
            goal: mvResult.combined_path[mvResult.combined_path.length - 1],
          },
          null,
        )
        await onRefreshHistory()
      }
    } catch (err) {
      setError(err.message || 'Route calculation failed.')
    } finally {
      setLoading(false)
    }
  }

  const handleCompare = async () => {
    const target = resolveSingleTarget()
    if (!activeSelectedTeam || !target) {
      setError('Available rescue team and a target victim/destination are required for comparison.')
      return
    }
    setError('')
    setLoading(true)
    try {
      if (isStreetEngine) {
        const { obstacles: obsList, hazards: hazList } = buildRoadObstaclesAndHazards()
        const payload = {
          start_lat: activeSelectedTeam.latitude,
          start_lng: activeSelectedTeam.longitude,
          goal_lat: target.lat,
          goal_lng: target.lng,
          strategy,
          allow_hazards: allowHazards,
          max_snap_distance_m: Number(maxSnapMeters) || 500,
          obstacles: obsList,
          hazards: hazList,
        }
        const comp = isIndia
          ? await compareIndiaRoutes({
              ...payload,
              region_id: selectedRegionId || null,
            })
          : await compareRoadRoutes(payload)
        setCompareSummary(comp)
        onRouteComputed(comp.astar, comp.dijkstra)
      } else {
        const { grid, risk_matrix, geo_bounds, start, gridSize } = buildRoutingGrid({
          team: activeSelectedTeam,
          victims,
          obstacles,
          hazards,
          destination: target,
        })
        const goal = geoToGridCell(target.lat, target.lng, geo_bounds, gridSize)
        const comp = await compareRoutes({
          grid,
          risk_matrix,
          start,
          goal,
          movement_mode: movementMode,
          strategy,
          allow_hazards: allowHazards,
          geo_bounds,
        })
        setCompareSummary(comp)
        onRouteComputed(comp.astar, comp.dijkstra)
      }
    } catch (err) {
      setError(err.message || 'Comparison failed.')
    } finally {
      setLoading(false)
    }
  }

  const handleReroute = async () => {
    if (!rescueTeam) return
    const target = resolveSingleTarget()
    if (!target) return
    setError('')
    setLoading(true)
    try {
      if (isRoad && activeRoute?.edge_ids) {
        const { obstacles: obsList, hazards: hazList } = buildRoadObstaclesAndHazards()
        const res = await rerouteRoadRoute({
          start_lat: rescueTeam.latitude,
          start_lng: rescueTeam.longitude,
          goal_lat: target.lat,
          goal_lng: target.lng,
          algorithm,
          strategy,
          allow_hazards: allowHazards,
          max_snap_distance_m: Number(maxSnapMeters) || 500,
          obstacles: obsList,
          hazards: hazList,
          original_edge_ids: activeRoute.edge_ids,
          original_total_cost: activeRoute.total_cost,
          persist: true,
        })
        setRerouteSummary(res)
        onRouteComputed(res.updated_route, null)
        await onRefreshHistory()
      } else if (!isStreetEngine && activeRoute?.path) {
        const { grid, risk_matrix, geo_bounds, start, gridSize } = buildRoutingGrid({
          team: rescueTeam,
          victims,
          obstacles,
          hazards,
          destination: target,
        })
        const goal = geoToGridCell(target.lat, target.lng, geo_bounds, gridSize)
        const res = await reroutePath({
          grid,
          risk_matrix,
          start,
          goal,
          algorithm,
          movement_mode: movementMode,
          strategy,
          allow_hazards: allowHazards,
          geo_bounds,
          original_path: activeRoute.path,
          original_total_cost: activeRoute.total_cost,
          persist: true,
        })
        setRerouteSummary(res)
        onRouteComputed(res.updated_route, null)
        await onRefreshHistory()
      }
    } catch (err) {
      setError(err.message || 'Rerouting failed.')
    } finally {
      setLoading(false)
    }
  }

  const activePolyline = activeRoute?.geometry || activeRoute?.geo_path || null
  const comparePolyline = comparisonRoute?.geometry || comparisonRoute?.geo_path || null

  return (
    <>
      <div className="section-header">
        <div>
          <h2>Route Planner</h2>
          <p className="section-subtitle">
            {isIndia
              ? 'India-wide offline OpenStreetMap PBF regional routing (no live traffic or GPS)'
              : isRoad
                ? 'OSMnx Overpass road-network routing (no live traffic or GPS)'
                : 'Legacy 24x24 discrete grid approximation'}
          </p>
        </div>
      </div>

      <div className="split-layout">
        <div className="panel">
          {/* Routing Engine Selector */}
          <div className="form-field" style={{ marginBottom: '0.9rem' }}>
            <label htmlFor="engine-select">Routing Engine</label>
            <select
              id="engine-select"
              className="select"
              value={engine}
              onChange={(e) => {
                setEngine(e.target.value)
                setError('')
                setCompareSummary(null)
              }}
            >
              <option value="india">India PBF Regional Routing (Offline OSM)</option>
              <option value="road">OSMnx Road Network (Online Overpass)</option>
              <option value="grid">Grid Approximation (Legacy)</option>
            </select>
          </div>

          {isIndia && (
            <div className="notice-box" style={{ marginBottom: '0.9rem', padding: '0.75rem', gap: '0.55rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
                <strong>
                  <Database size={14} style={{ verticalAlign: 'middle', marginRight: '0.35rem' }} />
                  India PBF: {indiaStatus?.pbf_available ? 'Ready (~1.61 GB)' : 'Missing'}
                </strong>
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  onClick={handleExtractIndiaClick}
                  disabled={downloading || !indiaStatus?.pbf_available}
                >
                  <Download size={14} />
                  {downloading ? 'Extracting...' : `Extract Region (${extractRadiusKm} km)`}
                </button>
              </div>

              <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', flexWrap: 'wrap' }}>
                <label style={{ fontSize: '0.78rem' }}>
                  Radius (km):
                  <input
                    type="number"
                    min="0.5"
                    max="10"
                    step="0.5"
                    className="input"
                    style={{ width: '70px', marginLeft: '0.35rem', padding: '0.2rem 0.4rem' }}
                    value={extractRadiusKm}
                    onChange={(e) => setExtractRadiusKm(e.target.value)}
                  />
                </label>
                {indiaRegions.length > 0 && (
                  <select
                    className="select"
                    style={{ flex: 1, minWidth: '150px', padding: '0.25rem 0.45rem', fontSize: '0.78rem' }}
                    value={selectedRegionId}
                    onChange={(e) => setSelectedRegionId(e.target.value)}
                    aria-label="Cached India region"
                  >
                    <option value="">Auto-select covering region ({indiaRegions.length} cached)</option>
                    {indiaRegions.map((reg) => (
                      <option key={reg.region_id} value={reg.region_id}>
                        {reg.region_id.slice(0, 8)} ({reg.node_count} nodes, {reg.edge_count} edges)
                      </option>
                    ))}
                  </select>
                )}
              </div>

              {extractMessage && (
                <span style={{ fontSize: '0.78rem', color: '#22d3ee' }}>{extractMessage}</span>
              )}
            </div>
          )}

          {isRoad && (
            <div className="notice-box" style={{ marginBottom: '0.9rem', padding: '0.75rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.5rem' }}>
                <strong>
                  <Route size={14} style={{ verticalAlign: 'middle', marginRight: '0.35rem' }} />
                  OSMnx Graph: {roadStatus?.loaded ? 'Loaded' : 'Not Loaded'}
                </strong>
                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
                  onClick={handleDownloadClick}
                  disabled={downloading}
                >
                  <Download size={14} />
                  {downloading ? 'Downloading...' : roadStatus?.loaded ? 'Refresh Area' : 'Download Road Network'}
                </button>
              </div>
              {roadStatus?.loaded ? (
                <span style={{ fontSize: '0.78rem', color: '#94a3b8' }}>
                  {roadStatus.node_count} nodes • {roadStatus.edge_count} directed edges ({roadStatus.network_type})
                </span>
              ) : (
                <span style={{ fontSize: '0.78rem', color: '#fbbf24' }}>
                  Download the OpenStreetMap road network around your rescue area before calculating street routes.
                </span>
              )}
              {downloadMessage && (
                <span style={{ fontSize: '0.78rem', color: '#22d3ee', display: 'block', marginTop: '0.25rem' }}>
                  {downloadMessage}
                </span>
              )}
            </div>
          )}

          {validation && (isStreetEngine || planningMode === 'single') && (
            <div
              className="notice-box"
              style={{
                marginBottom: '0.9rem',
                padding: '0.75rem',
                borderColor: validation.route_available ? 'rgba(34, 197, 94, 0.35)' : 'rgba(245, 158, 11, 0.45)',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.5rem' }}>
                <strong>
                  Coverage &amp; Diagnostics ({validation.routing_engine.toUpperCase()})
                </strong>
                <span style={{ fontSize: '0.76rem', color: validation.route_available ? '#22c55e' : '#fbbf24', fontWeight: 600 }}>
                  {validating ? 'Checking...' : validation.route_available ? 'READY' : validation.error_code}
                </span>
              </div>
              <div style={{ fontSize: '0.76rem', color: '#cbd5e1', display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(170px, 1fr))', gap: '0.25rem 0.75rem', marginTop: '0.35rem' }}>
                <span>Graph Loaded: {validation.graph_loaded ? 'Yes' : 'No'}</span>
                <span>Size: {validation.node_count} nodes / {validation.edge_count} edges</span>
                <span>
                  Start Covered: {validation.start_covered ? 'Yes' : 'No'}
                  {validation.start_snap_distance_m != null ? ` (${validation.start_snap_distance_m}m)` : ''}
                </span>
                <span>
                  Destination Covered: {validation.destination_covered ? 'Yes' : 'No'}
                  {validation.destination_snap_distance_m != null ? ` (${validation.destination_snap_distance_m}m)` : ''}
                </span>
                <span>Connectivity: {validation.connected ? 'Connected' : 'Disconnected'}</span>
                {validation.graph_bounds && (
                  <span>
                    Bounds: [{validation.graph_bounds.min_lat.toFixed(3)}..{validation.graph_bounds.max_lat.toFixed(3)}], [{validation.graph_bounds.min_lng.toFixed(3)}..{validation.graph_bounds.max_lng.toFixed(3)}]
                  </span>
                )}
              </div>
              {!validation.route_available && (
                <span style={{ fontSize: '0.78rem', color: '#fbbf24', display: 'block', marginTop: '0.35rem' }}>
                  {validation.error_message}
                </span>
              )}
            </div>
          )}

          {!isStreetEngine && (
            <div className="mode-toolbar" style={{ marginBottom: '0.9rem' }}>
              <button
                type="button"
                className={`mode-btn ${planningMode === 'single' ? 'active' : ''}`}
                onClick={() => setPlanningMode('single')}
              >
                <Navigation size={14} />
                Single Target
              </button>
              <button
                type="button"
                className={`mode-btn ${planningMode === 'multi' ? 'active' : ''}`}
                onClick={() => setPlanningMode('multi')}
              >
                <Users size={14} />
                Multi-Victim
              </button>
            </div>
          )}

          <form className="form-grid" onSubmit={handlePlan}>
            <div className="form-field">
              <label htmlFor="team-select">Rescue Team ({selectableTeams.length} selectable)</label>
              <select
                id="team-select"
                className="select"
                value={activeSelectedTeam ? String(activeSelectedTeam.id) : ''}
                onChange={(e) => setSelectedTeamId(e.target.value)}
              >
                {selectableTeams.length === 0 ? (
                  <option value="">No available teams</option>
                ) : (
                  selectableTeams.map((t) => (
                    <option key={t.id} value={String(t.id)}>
                      {t.name} ({t.team_type || 'General'} • {t.status})
                    </option>
                  ))
                )}
              </select>
              <label style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.76rem', color: '#94a3b8', marginTop: '0.2rem' }}>
                <input
                  type="checkbox"
                  checked={allowTeamOverride}
                  onChange={(e) => setAllowTeamOverride(e.target.checked)}
                />
                Manual override: include Busy/Offline teams
              </label>
            </div>

            {isStreetEngine || planningMode === 'single' ? (
              <div className="form-field">
                <label htmlFor="dest-select">Target Victim (or Map Destination)</label>
                <select
                  id="dest-select"
                  className="select"
                  value={selectedVictimId}
                  onChange={(e) => setSelectedVictimId(e.target.value)}
                >
                  <option value="">-- Select victim --</option>
                  {victims.map((v) => (
                    <option key={v.id} value={String(v.id)}>
                      #{v.id} — {v.identifier} ({v.priority})
                    </option>
                  ))}
                </select>
                {destination && (
                  <span style={{ fontSize: '0.76rem', color: '#22d3ee' }}>
                    Using map destination: {destination.label}
                  </span>
                )}
              </div>
            ) : (
              <div className="form-field">
                <label>Select Victims ({multiVictimIds.length} chosen)</label>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.35rem', maxHeight: '140px', overflowY: 'auto', padding: '0.4rem', background: '#090e1a', borderRadius: '6px' }}>
                  {victims.map((v) => (
                    <label key={v.id} style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.82rem' }}>
                      <input
                        type="checkbox"
                        checked={multiVictimIds.includes(v.id)}
                        onChange={() => toggleMultiVictim(v.id)}
                      />
                      #{v.id} {v.identifier} ({v.priority})
                    </label>
                  ))}
                </div>
                <select
                  className="select"
                  style={{ marginTop: '0.4rem' }}
                  value={orderingStrategy}
                  onChange={(e) => setOrderingStrategy(e.target.value)}
                >
                  <option value="nearest_neighbor">Nearest Neighbor (Heuristic)</option>
                  <option value="priority_first">Priority First (Heuristic)</option>
                </select>
                <label style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', marginTop: '0.4rem', fontSize: '0.82rem' }}>
                  <input
                    type="checkbox"
                    checked={returnToBase}
                    onChange={(e) => setReturnToBase(e.target.checked)}
                  />
                  Return to Base
                </label>
              </div>
            )}

            <div className="two-col-grid" style={{ gap: '0.65rem' }}>
              <div className="form-field">
                <label htmlFor="strategy-select">Route Strategy</label>
                <select
                  id="strategy-select"
                  className="select"
                  value={strategy}
                  onChange={(e) => setStrategy(e.target.value)}
                >
                  <option value="shortest">Shortest</option>
                  <option value="balanced">Balanced</option>
                  <option value="safest">Safest Modeled</option>
                </select>
              </div>
              <div className="form-field">
                <label htmlFor="algo-select">Algorithm</label>
                <select
                  id="algo-select"
                  className="select"
                  value={algorithm}
                  onChange={(e) => setAlgorithm(e.target.value)}
                >
                  <option value="astar">A* Search</option>
                  <option value="dijkstra">Dijkstra</option>
                </select>
              </div>
            </div>

            <div className="two-col-grid" style={{ gap: '0.65rem' }}>
              {isStreetEngine ? (
                <div className="form-field">
                  <label htmlFor="snap-input">Max Snap Distance (m)</label>
                  <input
                    id="snap-input"
                    type="number"
                    min="10"
                    max="5000"
                    className="input"
                    value={maxSnapMeters}
                    onChange={(e) => setMaxSnapMeters(e.target.value)}
                  />
                </div>
              ) : (
                <div className="form-field">
                  <label htmlFor="move-select">Movement</label>
                  <select
                    id="move-select"
                    className="select"
                    value={movementMode}
                    onChange={(e) => setMovementMode(e.target.value)}
                  >
                    <option value="8">8-Directional</option>
                    <option value="4">4-Directional</option>
                  </select>
                </div>
              )}

              <label style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.82rem', alignSelf: 'end', paddingBottom: '0.45rem' }}>
                <input
                  type="checkbox"
                  checked={allowHazards}
                  onChange={(e) => setAllowHazards(e.target.checked)}
                />
                Allow Hazards (Penalized)
              </label>
            </div>

            {error && <div className="form-error">{error}</div>}

            <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
              <button
                type="submit"
                className="btn btn-primary"
                disabled={loading || ((isStreetEngine || planningMode === 'single') && validation !== null && !validation.route_available)}
              >
                <Navigation size={15} />
                {loading ? 'Calculating...' : 'Calculate Route'}
              </button>
              {(isStreetEngine || planningMode === 'single') && (
                <button
                  type="button"
                  className="btn btn-ghost"
                  onClick={handleCompare}
                  disabled={loading || (validation !== null && !validation.route_available)}
                >
                  <GitCompare size={15} />
                  Compare A* vs Dijkstra
                </button>
              )}
              {activeRoute && !isIndia && (isRoad || planningMode === 'single') && (
                <button
                  type="button"
                  className="btn btn-ghost"
                  onClick={handleReroute}
                  disabled={loading}
                >
                  <RefreshCw size={15} />
                  Reroute
                </button>
              )}
            </div>
          </form>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.1rem', minWidth: 0 }}>
          <div className="panel">
            <h3 className="panel-title" style={{ marginBottom: '0.85rem' }}>
              {isStreetEngine ? 'Real-World Road Route Visualization' : 'Grid Route Visualization'}
            </h3>
            <MapView
              rescueTeam={activeSelectedTeam}
              teams={teams}
              destination={destination}
              victims={victims}
              obstacles={obstacles}
              hazards={hazards}
              activeRoutePath={activePolyline}
              comparisonRoutePath={comparePolyline}
              snappedStart={activeRoute?.snapped_start || null}
              snappedGoal={activeRoute?.snapped_goal || null}
              zoom={settings.defaultZoom}
              mapStyle={settings.mapStyle}
              showHazardRadius={settings.showHazardRadius}
              height={540}
            />
          </div>

          {activeRoute && (
            <div className="notice-box">
              <strong>
                {activeRoute.algorithm?.toUpperCase()} ({activeRoute.strategy})
              </strong>
              {activeRoute.distance_m !== undefined ? (
                <>
                  <span>
                    Road Distance: <strong>{activeRoute.distance_m.toFixed(1)} m</strong> (
                    {(activeRoute.distance_m / 1000).toFixed(2)} km)
                  </span>
                  <span>
                    Total Cost: <strong>{activeRoute.total_cost}</strong> (Risk Cost:{' '}
                    {activeRoute.risk_cost})
                  </span>
                  <span>
                    Snap: Start {activeRoute.start_snap_distance_m}m • Goal{' '}
                    {activeRoute.goal_snap_distance_m}m
                  </span>
                  <span>
                    Explored: {activeRoute.explored_nodes} nodes • Time:{' '}
                    {activeRoute.execution_time_ms} ms
                  </span>
                  {activeRoute.warnings?.length > 0 && (
                    <span style={{ color: '#fbbf24' }}>{activeRoute.warnings.join(' ')}</span>
                  )}
                </>
              ) : (
                <>
                  <span>
                    Total Cost: <strong>{activeRoute.total_cost}</strong> (Move:{' '}
                    {activeRoute.movement_cost}, Risk: {activeRoute.risk_cost})
                  </span>
                  <span>
                    Steps: {activeRoute.path_length} • Explored: {activeRoute.explored_nodes}
                  </span>
                </>
              )}
              {onSaveMission && activeSelectedTeam && resolveSingleTarget() && (
                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
                  style={{ marginTop: '0.4rem', alignSelf: 'flex-start' }}
                  onClick={async () => {
                    const target = resolveSingleTarget()
                    await onSaveMission({
                      name: `${activeSelectedTeam.name} -> ${target.label}`,
                      destination_latitude: target.lat,
                      destination_longitude: target.lng,
                      priority: 'High',
                      rescue_team_id: activeSelectedTeam.id,
                    })
                    setMissionSavedMsg('Mission saved to SQLite.')
                  }}
                >
                  Save Route &amp; Mission
                </button>
              )}
              {missionSavedMsg && (
                <span style={{ color: '#22c55e', fontSize: '0.78rem' }}>{missionSavedMsg}</span>
              )}
            </div>
          )}

          {compareSummary && (
            <div className="notice-box">
              <strong>A* vs Dijkstra Comparison</strong>
              <span>Optimal Costs Match: {String(compareSummary.optimal_costs_match)}</span>
              <span>
                A* Explored: {compareSummary.astar.explored_nodes} ({compareSummary.astar.execution_time_ms} ms)
              </span>
              <span>
                Dijkstra Explored: {compareSummary.dijkstra.explored_nodes} ({compareSummary.dijkstra.execution_time_ms} ms)
              </span>
            </div>
          )}

          {rerouteSummary && (
            <div className="notice-box">
              <strong>Dynamic Reroute Result</strong>
              <span>Original Path Valid: {String(rerouteSummary.original_path_valid)}</span>
              {rerouteSummary.invalidation_reasons?.length > 0 && (
                <span>Reasons: {rerouteSummary.invalidation_reasons.join('; ')}</span>
              )}
            </div>
          )}

          {multiSummary && (
            <div className="notice-box">
              <strong>Multi-Victim Visiting Order: {multiSummary.visiting_order.join(' -> ')}</strong>
              {multiSummary.unreachable_victims.length > 0 && (
                <span style={{ color: '#f87171' }}>
                  Unreachable: {multiSummary.unreachable_victims.map((u) => `#${u.id} (${u.reason})`).join(', ')}
                </span>
              )}
            </div>
          )}
        </div>
      </div>
    </>
  )
}
