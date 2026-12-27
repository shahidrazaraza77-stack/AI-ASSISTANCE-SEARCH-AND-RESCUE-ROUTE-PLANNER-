import { useCallback, useEffect, useState } from 'react'
import DashboardLayout from './layouts/DashboardLayout.jsx'
import Analytics from './pages/Analytics.jsx'
import DisasterIntel from './pages/DisasterIntel.jsx'
import HazardZones from './pages/HazardZones.jsx'
import Missions from './pages/Missions.jsx'
import Overview from './pages/Overview.jsx'
import RescueMap from './pages/RescueMap.jsx'
import RescueTeams from './pages/RescueTeams.jsx'
import RoutePlanner from './pages/RoutePlanner.jsx'
import Settings from './pages/Settings.jsx'
import Victims from './pages/Victims.jsx'
import * as api from './services/api.js'
import {
  DEFAULT_SETTINGS,
  DEMO_HAZARDS,
  DEMO_MISSIONS,
  DEMO_RESCUE_TEAM,
  DEMO_VICTIMS,
} from './services/demoData.js'
import { buildRoutingGrid, geoToGridCell } from './utils/geoGrid.js'

export default function App({ theme = 'dark', onSetTheme, onToggleTheme }) {
  const [activePage, setActivePage] = useState('overview')
  const [teams, setTeams] = useState([])
  const [victims, setVictims] = useState([])
  const [obstacles, setObstacles] = useState([])
  const [hazards, setHazards] = useState([])
  const [hazardEvents, setHazardEvents] = useState([])
  const [missions, setMissions] = useState([])
  const [routeHistory, setRouteHistory] = useState([])
  const [destination, setDestination] = useState(null)
  const [activeRoute, setActiveRoute] = useState(null)
  const [comparisonRoute, setComparisonRoute] = useState(null)
  const [roadStatus, setRoadStatus] = useState({ loaded: false })
  const [indiaStatus, setIndiaStatus] = useState({ pbf_available: false, cached_region_count: 0 })
  const [indiaRegions, setIndiaRegions] = useState([])
  const [settings, setSettings] = useState(DEFAULT_SETTINGS)
  const [loading, setLoading] = useState(true)
  const [apiError, setApiError] = useState('')
  const [backendHealth, setBackendHealth] = useState({
    status: 'offline',
    message: 'Checking backend...',
  })

  const loadAllData = useCallback(async () => {
    setLoading(true)
    setApiError('')
    try {
      const [t, v, o, h, m, r, rs, indStat, indRegs] = await Promise.all([
        api.fetchTeams(),
        api.fetchVictims(),
        api.fetchObstacles(),
        api.fetchHazards(),
        api.fetchMissions(),
        api.fetchRouteHistory(),
        api.fetchRoadNetworkStatus(),
        api.fetchIndiaDataStatus(),
        api.fetchIndiaRegions(),
      ])
      setTeams(t)
      setVictims(v)
      setObstacles(o)
      setHazards(h)
      setMissions(m)
      setRouteHistory(r)
      setRoadStatus(rs)
      setIndiaStatus(indStat)
      setIndiaRegions(indRegs)
    } catch (err) {
      setApiError(err.message || 'Could not load records from FastAPI backend.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    api.checkBackendHealth(controller.signal).then(setBackendHealth)
    loadAllData()
    return () => controller.abort()
  }, [loadAllData])

  const activeTeam = teams[0] || null

  const refreshHistory = async () => {
    try {
      const r = await api.fetchRouteHistory()
      setRouteHistory(r)
    } catch {
      // ignore transient refresh failure
    }
  }

  const handleCreateTeam = async (payload) => {
    setApiError('')
    try {
      const created = await api.createTeam(payload)
      setTeams((prev) => [created, ...prev])
      return created
    } catch (err) {
      setApiError(err.message)
      return null
    }
  }

  const handleUpdateTeam = async (id, patch) => {
    setApiError('')
    try {
      const updated = await api.updateTeam(id, patch)
      setTeams((prev) => prev.map((t) => (t.id === id ? updated : t)))
      return updated
    } catch (err) {
      setApiError(err.message)
      return null
    }
  }

  const handleDeleteTeam = async (id) => {
    setApiError('')
    try {
      await api.deleteTeam(id)
      setTeams((prev) => prev.filter((t) => t.id !== id))
    } catch (err) {
      setApiError(err.message)
    }
  }

  const handleRecordTeamGps = async (id, payload) => {
    setApiError('')
    try {
      const loc = await api.recordTeamLocation(id, payload)
      setTeams((prev) =>
        prev.map((t) =>
          t.id === id
            ? {
                ...t,
                latitude: loc.latitude,
                longitude: loc.longitude,
                updated_at: loc.recorded_at,
              }
            : t,
        ),
      )
      return loc
    } catch (err) {
      setApiError(err.message)
      return null
    }
  }

  const handleSetTeamLocation = async (lat, lng) => {
    setApiError('')
    try {
      if (activeTeam) {
        const updated = await api.updateTeam(activeTeam.id, {
          latitude: lat,
          longitude: lng,
        })
        setTeams((prev) => prev.map((t) => (t.id === updated.id ? updated : t)))
        return updated
      }
      const created = await api.createTeam({
        name: 'Alpha Command Base',
        latitude: lat,
        longitude: lng,
        status: 'Available',
      })
      setTeams((prev) => [created, ...prev])
      return created
    } catch (err) {
      setApiError(err.message)
      return null
    }
  }

  const handleAddVictim = async (payload) => {
    setApiError('')
    try {
      const created = await api.createVictim(payload)
      setVictims((prev) => [created, ...prev])
      return created
    } catch (err) {
      setApiError(err.message)
      return null
    }
  }

  const handleUpdateVictim = async (id, patch) => {
    setApiError('')
    try {
      const updated = await api.updateVictim(id, patch)
      setVictims((prev) => prev.map((v) => (v.id === id ? updated : v)))
    } catch (err) {
      setApiError(err.message)
    }
  }

  const handleToggleRescued = async (victim) => {
    const nextStatus = victim.status === 'Rescued' ? 'Pending' : 'Rescued'
    await handleUpdateVictim(victim.id, { status: nextStatus })
  }

  const handleDeleteVictim = async (id) => {
    setApiError('')
    try {
      await api.deleteVictim(id)
      setVictims((prev) => prev.filter((v) => v.id !== id))
    } catch (err) {
      setApiError(err.message)
    }
  }

  const handleAddObstacle = async (payload) => {
    setApiError('')
    try {
      const created = await api.createObstacle(payload)
      setObstacles((prev) => [created, ...prev])
      return created
    } catch (err) {
      setApiError(err.message)
      return null
    }
  }

  const handleToggleObstacle = async (obstacle) => {
    setApiError('')
    try {
      const updated = await api.updateObstacle(obstacle.id, {
        is_active: !obstacle.is_active,
      })
      setObstacles((prev) => prev.map((o) => (o.id === obstacle.id ? updated : o)))
    } catch (err) {
      setApiError(err.message)
    }
  }

  const handleDeleteObstacle = async (id) => {
    setApiError('')
    try {
      await api.deleteObstacle(id)
      setObstacles((prev) => prev.filter((o) => o.id !== id))
    } catch (err) {
      setApiError(err.message)
    }
  }

  const handleAddHazard = async (payload) => {
    setApiError('')
    try {
      const created = await api.createHazard(payload)
      setHazards((prev) => [created, ...prev])
      return created
    } catch (err) {
      setApiError(err.message)
      return null
    }
  }

  const handleUpdateHazard = async (id, patch) => {
    setApiError('')
    try {
      const updated = await api.updateHazard(id, patch)
      setHazards((prev) => prev.map((h) => (h.id === id ? updated : h)))
    } catch (err) {
      setApiError(err.message)
    }
  }

  const handleToggleHazard = async (hazard) => {
    await handleUpdateHazard(hazard.id, { is_active: !hazard.is_active })
  }

  const handleDeleteHazard = async (id) => {
    setApiError('')
    try {
      await api.deleteHazard(id)
      setHazards((prev) => prev.filter((h) => h.id !== id))
    } catch (err) {
      setApiError(err.message)
    }
  }

  const handleAddMission = async (payload) => {
    setApiError('')
    try {
      const created = await api.createMission(payload)
      setMissions((prev) => [created, ...prev])
    } catch (err) {
      setApiError(err.message)
    }
  }

  const handleCycleMissionStatus = async (mission) => {
    setApiError('')
    const nextStatus = mission.status === 'Active' ? 'Completed' : 'Active'
    try {
      const updated = await api.updateMission(mission.id, { status: nextStatus })
      setMissions((prev) => prev.map((m) => (m.id === mission.id ? updated : m)))
    } catch (err) {
      setApiError(err.message)
    }
  }

  const handleDeleteRouteRecord = async (id) => {
    setApiError('')
    try {
      await api.deleteRouteHistory(id)
      setRouteHistory((prev) => prev.filter((r) => r.id !== id))
    } catch (err) {
      setApiError(err.message)
    }
  }

  const handleDownloadRoadNetwork = async (boundsOrCenter) => {
    const payload =
      boundsOrCenter?.min_lat !== undefined
        ? { ...boundsOrCenter, network_type: 'drive' }
        : {
            center_lat: boundsOrCenter?.center_lat ?? 30.3165,
            center_lng: boundsOrCenter?.center_lng ?? 78.0322,
            radius_km: boundsOrCenter?.radius_km ?? 2.0,
            network_type: 'drive',
          }
    const status = await api.downloadRoadNetwork(payload)
    setRoadStatus(status)
    return status
  }

  const handleExtractIndiaRegion = async (boundsOrCenter) => {
    const payload =
      boundsOrCenter?.min_lat !== undefined
        ? boundsOrCenter
        : {
            center_lat: boundsOrCenter?.center_lat ?? 30.31875,
            center_lng: boundsOrCenter?.center_lng ?? 78.03385,
            radius_km: boundsOrCenter?.radius_km ?? 2.0,
            force_refresh: boundsOrCenter?.force_refresh ?? false,
          }
    const extracted = await api.extractIndiaRegion(payload)
    const [indStat, indRegs] = await Promise.all([
      api.fetchIndiaDataStatus(),
      api.fetchIndiaRegions(),
    ])
    setIndiaStatus(indStat)
    setIndiaRegions(indRegs)
    return extracted
  }

  const handleRerouteActive = async () => {
    if (!activeTeam || !activeRoute) return
    setApiError('')
    try {
      const targetGeo =
        destination ||
        (victims[0]
          ? { lat: victims[0].latitude, lng: victims[0].longitude }
          : null)
      if (!targetGeo) return

      if (activeRoute.edge_ids) {
        const res = await api.rerouteRoadRoute({
          start_lat: activeTeam.latitude,
          start_lng: activeTeam.longitude,
          goal_lat: targetGeo.lat,
          goal_lng: targetGeo.lng,
          algorithm: activeRoute.algorithm === 'road_dijkstra' ? 'dijkstra' : 'astar',
          strategy: activeRoute.strategy || 'balanced',
          allow_hazards: true,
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
          original_edge_ids: activeRoute.edge_ids,
          original_total_cost: activeRoute.total_cost,
          persist: true,
        })
        setActiveRoute(res.updated_route)
        setComparisonRoute(null)
        await refreshHistory()
        return
      }

      if (!activeRoute.path) return
      const { grid, risk_matrix, geo_bounds, start, gridSize } = buildRoutingGrid({
        team: activeTeam,
        victims,
        obstacles,
        hazards,
        destination: targetGeo,
      })
      const goal = geoToGridCell(targetGeo.lat, targetGeo.lng, geo_bounds, gridSize)
      const res = await api.reroutePath({
        grid,
        risk_matrix,
        start,
        goal,
        algorithm: activeRoute.algorithm || 'astar',
        movement_mode: '8',
        strategy: activeRoute.strategy || 'balanced',
        allow_hazards: true,
        geo_bounds,
        original_path: activeRoute.path,
        original_total_cost: activeRoute.total_cost,
        persist: true,
      })
      setActiveRoute(res.updated_route)
      setComparisonRoute(null)
      await refreshHistory()
    } catch (err) {
      setApiError(`Reroute failed: ${err.message}`)
    }
  }

  const handleSeedDemoData = async () => {
    setLoading(true)
    setApiError('')
    try {
      const team = await api.createTeam({
        name: DEMO_RESCUE_TEAM.name,
        latitude: DEMO_RESCUE_TEAM.lat,
        longitude: DEMO_RESCUE_TEAM.lng,
        status: 'Available',
      })
      for (const v of DEMO_VICTIMS) {
        await api.createVictim({
          identifier: v.id,
          latitude: v.lat,
          longitude: v.lng,
          priority: v.priority,
          status: v.status,
          description: v.label,
        })
      }
      for (const h of DEMO_HAZARDS) {
        if (h.type === 'Blocked Road') {
          await api.createObstacle({
            obstacle_type: 'Blocked Road',
            latitude: h.lat,
            longitude: h.lng,
            description: h.name,
            is_active: h.active,
          })
        } else {
          await api.createHazard({
            hazard_type: 'Flood Zone',
            latitude: h.lat,
            longitude: h.lng,
            severity: h.severity,
            radius: h.radiusMeters,
            description: h.name,
            is_active: h.active,
          })
        }
      }
      for (const m of DEMO_MISSIONS) {
        await api.createMission({
          name: m.name,
          priority: m.priority,
          status: m.status,
          rescue_team_id: team.id,
          destination_latitude: 30.3248,
          destination_longitude: 78.0412,
          description: m.destination,
        })
      }
      await loadAllData()
    } catch (err) {
      setApiError(err.message)
      setLoading(false)
    }
  }

  const notifications = [
    `Backend: ${backendHealth.status.toUpperCase()} (${backendHealth.message})`,
    `${victims.filter((v) => v.status !== 'Rescued').length} pending/active victims in SQLite.`,
    `${routeHistory.length} calculated routes saved in history.`,
  ]

  const renderPage = () => {
    switch (activePage) {
      case 'overview':
        return (
          <Overview
            teams={teams}
            victims={victims}
            obstacles={obstacles}
            hazards={hazards}
            hazardEvents={hazardEvents}
            missions={missions}
            routeHistory={routeHistory}
            activeRoute={activeRoute}
            backendHealth={backendHealth}
            settings={settings}
            onNavigate={setActivePage}
            onSeedDemoData={handleSeedDemoData}
            isBusy={loading}
          />
        )
      case 'map':
        return (
          <RescueMap
            rescueTeam={activeTeam}
            teams={teams}
            destination={destination}
            victims={victims}
            obstacles={obstacles}
            hazards={hazards}
            hazardEvents={hazardEvents}
            activeRoute={activeRoute}
            comparisonRoute={comparisonRoute}
            settings={settings}
            onSetTeamLocation={handleSetTeamLocation}
            onSetDestination={setDestination}
            onClearDestination={() => setDestination(null)}
            onAddVictim={handleAddVictim}
            onUpdateVictim={handleUpdateVictim}
            onToggleRescued={handleToggleRescued}
            onDeleteVictim={handleDeleteVictim}
            onAddObstacle={handleAddObstacle}
            onToggleObstacle={handleToggleObstacle}
            onDeleteObstacle={handleDeleteObstacle}
            onAddHazard={handleAddHazard}
            onUpdateHazard={handleUpdateHazard}
            onToggleHazard={handleToggleHazard}
            onDeleteHazard={handleDeleteHazard}
            onRerouteActive={handleRerouteActive}
          />
        )
      case 'planner':
        return (
          <RoutePlanner
            rescueTeam={activeTeam}
            teams={teams}
            destination={destination}
            victims={victims}
            obstacles={obstacles}
            hazards={hazards}
            hazardEvents={hazardEvents}
            activeRoute={activeRoute}
            comparisonRoute={comparisonRoute}
            roadStatus={roadStatus}
            indiaStatus={indiaStatus}
            indiaRegions={indiaRegions}
            settings={settings}
            onDownloadRoadNetwork={handleDownloadRoadNetwork}
            onExtractIndiaRegion={handleExtractIndiaRegion}
            onRouteComputed={(primary, secondary) => {
              setActiveRoute(primary)
              setComparisonRoute(secondary)
            }}
            onRefreshHistory={refreshHistory}
            onSaveMission={handleAddMission}
          />
        )
      case 'teams':
        return (
          <RescueTeams
            teams={teams}
            victims={victims}
            settings={settings}
            onCreateTeam={handleCreateTeam}
            onUpdateTeam={handleUpdateTeam}
            onDeleteTeam={handleDeleteTeam}
            onRecordTeamGps={handleRecordTeamGps}
          />
        )
      case 'victims':
        return (
          <Victims
            victims={victims}
            settings={settings}
            onAddVictim={handleAddVictim}
            onToggleRescued={handleToggleRescued}
            onDeleteVictim={handleDeleteVictim}
          />
        )
      case 'hazards':
        return (
          <HazardZones
            obstacles={obstacles}
            hazards={hazards}
            settings={settings}
            onAddObstacle={handleAddObstacle}
            onToggleObstacle={handleToggleObstacle}
            onDeleteObstacle={handleDeleteObstacle}
            onAddHazard={handleAddHazard}
            onToggleHazard={handleToggleHazard}
            onDeleteHazard={handleDeleteHazard}
          />
        )
      case 'missions':
        return (
          <Missions
            missions={missions}
            teams={teams}
            settings={settings}
            onAddMission={handleAddMission}
            onCycleMissionStatus={handleCycleMissionStatus}
          />
        )
      case 'intel':
        return (
          <DisasterIntel
            rescueTeam={activeTeam}
            onEventsUpdated={setHazardEvents}
          />
        )
      case 'analytics':
        return (
          <Analytics
            victims={victims}
            missions={missions}
            obstacles={obstacles}
            hazards={hazards}
            routeHistory={routeHistory}
            onDeleteRouteRecord={handleDeleteRouteRecord}
          />
        )
      case 'settings':
        return (
          <Settings
            settings={{ ...settings, theme }}
            onUpdateSettings={(patch) => {
              if (patch.theme && onSetTheme) onSetTheme(patch.theme)
              setSettings((prev) => ({ ...prev, ...patch }))
            }}
            onResetSettings={() => {
              if (onSetTheme) onSetTheme('dark')
              setSettings(DEFAULT_SETTINGS)
            }}
          />
        )
      default:
        return null
    }
  }

  return (
    <DashboardLayout
      activePage={activePage}
      onNavigate={setActivePage}
      backendHealth={backendHealth}
      notifications={notifications}
      showDemoBanner={settings.showDemoBanner}
      theme={theme}
      onToggleTheme={onToggleTheme}
    >
      {apiError && (
        <div className="form-error" style={{ padding: '0.7rem 1rem', background: 'rgba(239,68,68,0.12)', borderRadius: '6px', border: '1px solid rgba(239,68,68,0.3)' }}>
          {apiError}
        </div>
      )}
      {loading && (
        <div style={{ fontSize: '0.84rem', color: '#94a3b8' }}>
          Syncing with FastAPI &amp; SQLite...
        </div>
      )}
      {renderPage()}
    </DashboardLayout>
  )
}
