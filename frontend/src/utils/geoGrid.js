/**
 * Discrete 2D grid <-> WGS84 coordinate conversion for FastAPI routing.
 * Note: Grid-based routes are spatial approximations over a bounding box
 * and do not follow actual road networks.
 */

const SEVERITY_SCORES = {
  Low: 1.0,
  Medium: 3.0,
  High: 6.0,
  Critical: 10.0,
}

export function computeGeoBounds(points, pad = 0.008) {
  const valid = points.filter(
    (p) => typeof p?.lat === 'number' && typeof p?.lng === 'number',
  )
  if (valid.length === 0) {
    return {
      min_lat: 30.30,
      max_lat: 30.34,
      min_lng: 78.01,
      max_lng: 78.05,
    }
  }
  const lats = valid.map((p) => p.lat)
  const lngs = valid.map((p) => p.lng)
  return {
    min_lat: Number((Math.min(...lats) - pad).toFixed(5)),
    max_lat: Number((Math.max(...lats) + pad).toFixed(5)),
    min_lng: Number((Math.min(...lngs) - pad).toFixed(5)),
    max_lng: Number((Math.max(...lngs) + pad).toFixed(5)),
  }
}

export function geoToGridCell(lat, lng, bounds, size = 24) {
  const latFrac = (bounds.max_lat - lat) / (bounds.max_lat - bounds.min_lat)
  const lngFrac = (lng - bounds.min_lng) / (bounds.max_lng - bounds.min_lng)
  const row = Math.min(size - 1, Math.max(0, Math.floor(latFrac * size)))
  const col = Math.min(size - 1, Math.max(0, Math.floor(lngFrac * size)))
  return [row, col]
}

export function buildRoutingGrid({
  team,
  victims = [],
  obstacles = [],
  hazards = [],
  destination = null,
  gridSize = 24,
}) {
  const corePoints = [
    team ? { lat: team.latitude, lng: team.longitude } : null,
    destination ? { lat: destination.lat, lng: destination.lng } : null,
    ...victims.map((v) => ({ lat: v.latitude, lng: v.longitude })),
  ]
  const geo_bounds = computeGeoBounds(corePoints)

  const inBounds = (lat, lng) =>
    lat >= geo_bounds.min_lat &&
    lat <= geo_bounds.max_lat &&
    lng >= geo_bounds.min_lng &&
    lng <= geo_bounds.max_lng

  const grid = Array.from({ length: gridSize }, () => Array(gridSize).fill(0))
  const risk_matrix = Array.from({ length: gridSize }, () =>
    Array(gridSize).fill(0.0),
  )

  // Place active hazards inside routing bounds (cell = 2, risk score based on severity & radius)
  hazards
    .filter((h) => h.is_active && inBounds(h.latitude, h.longitude))
    .forEach((h) => {
      const [hr, hc] = geoToGridCell(h.latitude, h.longitude, geo_bounds, gridSize)
      const score = SEVERITY_SCORES[h.severity] ?? 3.0
      const cellSpan = h.radius >= 350 ? 1 : 0
      for (let dr = -cellSpan; dr <= cellSpan; dr++) {
        for (let dc = -cellSpan; dc <= cellSpan; dc++) {
          const r = hr + dr
          const c = hc + dc
          if (r >= 0 && r < gridSize && c >= 0 && c < gridSize) {
            if (grid[r][c] !== 1) {
              grid[r][c] = 2
              risk_matrix[r][c] = Math.max(risk_matrix[r][c], score)
            }
          }
        }
      }
    })

  // Place active obstacles inside routing bounds (cell = 1, blocked)
  obstacles
    .filter((o) => o.is_active && inBounds(o.latitude, o.longitude))
    .forEach((o) => {
      const [orow, ocol] = geoToGridCell(
        o.latitude,
        o.longitude,
        geo_bounds,
        gridSize,
      )
      grid[orow][ocol] = 1
      risk_matrix[orow][ocol] = 0.0
    })

  const start = team
    ? geoToGridCell(team.latitude, team.longitude, geo_bounds, gridSize)
    : [0, 0]

  return { grid, risk_matrix, geo_bounds, start, gridSize }
}
