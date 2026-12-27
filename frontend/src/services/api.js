const rawApiBase = (import.meta.env.VITE_API_BASE_URL || '').trim().replace(/\/+$/, '')
const API_BASE_URL =
  rawApiBase ||
  (import.meta.env.DEV ? 'http://127.0.0.1:8000' : '')

if (!API_BASE_URL && import.meta.env.PROD) {
  console.error(
    'ORBIT RESCUE configuration error: VITE_API_BASE_URL is not set for production.',
  )
}

async function apiRequest(path, options = {}) {
  const { headers = {}, ...rest } = options
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...headers,
    },
    ...rest,
  })

  if (response.status === 204) {
    return null
  }

  let data = null
  try {
    data = await response.json()
  } catch {
    data = null
  }

  if (!response.ok) {
    const detail = data?.detail
    const message =
      typeof detail === 'string'
        ? detail
        : detail?.message ||
          (Array.isArray(detail) && detail[0]?.msg) ||
          `Request failed (HTTP ${response.status})`
    const err = new Error(message)
    err.status = response.status
    err.detail = detail
    throw err
  }

  return data
}

export async function checkBackendHealth(signal) {
  try {
    const data = await apiRequest('/health', { signal })
    return {
      status: data.status === 'healthy' ? 'online' : 'degraded',
      message: `${data.service} v${data.version}`,
    }
  } catch {
    return {
      status: 'offline',
      message: 'Backend API not reachable',
    }
  }
}

// Rescue Teams
export const fetchTeams = () => apiRequest('/api/teams')
export const createTeam = (payload) =>
  apiRequest('/api/teams', { method: 'POST', body: JSON.stringify(payload) })
export const updateTeam = (id, payload) =>
  apiRequest(`/api/teams/${id}`, { method: 'PUT', body: JSON.stringify(payload) })
export const deleteTeam = (id) =>
  apiRequest(`/api/teams/${id}`, { method: 'DELETE' })
export const recordTeamLocation = (id, payload) =>
  apiRequest(`/api/teams/${id}/location`, {
    method: 'POST',
    body: JSON.stringify(payload),
  })
export const fetchTeamLocations = (id) =>
  apiRequest(`/api/teams/${id}/locations`)

// Victims
export const fetchVictims = () => apiRequest('/api/victims')
export const createVictim = (payload) =>
  apiRequest('/api/victims', { method: 'POST', body: JSON.stringify(payload) })
export const updateVictim = (id, payload) =>
  apiRequest(`/api/victims/${id}`, { method: 'PUT', body: JSON.stringify(payload) })
export const deleteVictim = (id) =>
  apiRequest(`/api/victims/${id}`, { method: 'DELETE' })

// Obstacles
export const fetchObstacles = () => apiRequest('/api/obstacles')
export const createObstacle = (payload) =>
  apiRequest('/api/obstacles', { method: 'POST', body: JSON.stringify(payload) })
export const updateObstacle = (id, payload) =>
  apiRequest(`/api/obstacles/${id}`, { method: 'PUT', body: JSON.stringify(payload) })
export const deleteObstacle = (id) =>
  apiRequest(`/api/obstacles/${id}`, { method: 'DELETE' })

// Hazard Zones
export const fetchHazards = () => apiRequest('/api/hazards')
export const createHazard = (payload) =>
  apiRequest('/api/hazards', { method: 'POST', body: JSON.stringify(payload) })
export const updateHazard = (id, payload) =>
  apiRequest(`/api/hazards/${id}`, { method: 'PUT', body: JSON.stringify(payload) })
export const deleteHazard = (id) =>
  apiRequest(`/api/hazards/${id}`, { method: 'DELETE' })

// Missions
export const fetchMissions = () => apiRequest('/api/missions')
export const createMission = (payload) =>
  apiRequest('/api/missions', { method: 'POST', body: JSON.stringify(payload) })
export const updateMission = (id, payload) =>
  apiRequest(`/api/missions/${id}`, { method: 'PUT', body: JSON.stringify(payload) })
export const deleteMission = (id) =>
  apiRequest(`/api/missions/${id}`, { method: 'DELETE' })

// Routing & History
export const planRoute = (payload) =>
  apiRequest('/api/routes/plan', { method: 'POST', body: JSON.stringify(payload) })
export const validateRouteCoverage = (payload) =>
  apiRequest('/api/routes/validate', { method: 'POST', body: JSON.stringify(payload) })
export const compareRoutes = (payload) =>
  apiRequest('/api/routes/compare', { method: 'POST', body: JSON.stringify(payload) })
export const reroutePath = (payload) =>
  apiRequest('/api/routes/reroute', { method: 'POST', body: JSON.stringify(payload) })
export const planMultiVictim = (payload) =>
  apiRequest('/api/routes/multi-victim', { method: 'POST', body: JSON.stringify(payload) })
export const fetchRouteHistory = () => apiRequest('/api/routes/history')
export const deleteRouteHistory = (id) =>
  apiRequest(`/api/routes/history/${id}`, { method: 'DELETE' })

// Road Network (OpenStreetMap)
export const fetchRoadNetworkStatus = (params = null) => {
  const qs = params
    ? '?' + new URLSearchParams(params).toString()
    : ''
  return apiRequest(`/api/road-network/status${qs}`)
}
export const downloadRoadNetwork = (payload) =>
  apiRequest('/api/road-network/download', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
export const planRoadRoute = (payload) =>
  apiRequest('/api/road-network/plan', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
export const compareRoadRoutes = (payload) =>
  apiRequest('/api/road-network/compare', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
export const rerouteRoadRoute = (payload) =>
  apiRequest('/api/road-network/reroute', {
    method: 'POST',
    body: JSON.stringify(payload),
  })

// India PBF Regional Extraction & Routing
export const fetchIndiaDataStatus = () => apiRequest('/api/india-data/status')
export const fetchIndiaRegions = () => apiRequest('/api/india-data/regions')
export const extractIndiaRegion = (payload) =>
  apiRequest('/api/india-data/extract', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
export const planIndiaRoute = (payload) =>
  apiRequest('/api/india-data/route', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
export const compareIndiaRoutes = (payload) =>
  apiRequest('/api/india-data/compare', {
    method: 'POST',
    body: JSON.stringify(payload),
  })

// Disaster Intelligence, Road Risks, Alerts & Coordination (Phases 13-18)
export const fetchDisasterSources = () => apiRequest('/api/disaster-data/sources')
export const triggerDisasterSync = (payload = {}) =>
  apiRequest('/api/disaster-data/sync', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
export const fetchDisasterObservations = () =>
  apiRequest('/api/disaster-data/observations')
export const processHazardEvents = () =>
  apiRequest('/api/hazard-events/process', { method: 'POST' })
export const fetchHazardEvents = (activeOnly = true) =>
  apiRequest(`/api/hazard-events?active_only=${activeOnly}`)
export const confirmHazardBlocked = (id) =>
  apiRequest(`/api/hazard-events/${id}/confirm-blocked`, { method: 'PUT' })
export const calculateRoadRisks = () =>
  apiRequest('/api/road-risks/calculate', { method: 'POST' })
export const fetchRoadRisks = () => apiRequest('/api/road-risks')
export const monitorMissionsReroute = () =>
  apiRequest('/api/missions/monitor-reroute', { method: 'POST' })
export const fetchAlerts = () => apiRequest('/api/alerts')
export const acknowledgeAlert = (id) =>
  apiRequest(`/api/alerts/${id}/acknowledge`, { method: 'PUT' })
export const assignTeamCoordination = (strategy = 'balanced', includeBusy = false) =>
  apiRequest(
    `/api/coordination/assign?strategy=${strategy}&include_busy=${includeBusy}`,
    { method: 'POST' },
  )

export { API_BASE_URL }
