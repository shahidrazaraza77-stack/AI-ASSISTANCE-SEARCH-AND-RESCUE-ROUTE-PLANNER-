// Clearly labeled demonstration dataset for Phase 2 UI simulation.
// Coordinates centered around a simulated urban-flood sector (Dehradun / North India reference grid).

export const DEMO_RESCUE_TEAM = {
  id: 'TEAM-ALPHA',
  name: 'Alpha Command Base (Simulated)',
  lat: 30.3165,
  lng: 78.0322,
  note: 'Simulated starting staging point',
}

export const DEMO_VICTIMS = [
  {
    id: 'VIC-101',
    label: 'Sector A - Roofline Shelter (Demo)',
    lat: 30.3248,
    lng: 78.0412,
    priority: 'Critical',
    status: 'Pending',
    reportedAt: '2026-12-26 09:15',
  },
  {
    id: 'VIC-102',
    label: 'Sector B - Clinic Courtyard (Demo)',
    lat: 30.3112,
    lng: 78.0485,
    priority: 'High',
    status: 'In Progress',
    reportedAt: '2026-12-26 09:32',
  },
  {
    id: 'VIC-103',
    label: 'Sector C - Bridge East Approach (Demo)',
    lat: 30.3075,
    lng: 78.0218,
    priority: 'Medium',
    status: 'Rescued',
    reportedAt: '2026-12-26 08:40',
  },
  {
    id: 'VIC-104',
    label: 'Sector D - School Assembly Hall (Demo)',
    lat: 30.3292,
    lng: 78.0245,
    priority: 'High',
    status: 'Pending',
    reportedAt: '2026-12-26 10:05',
  },
]

export const DEMO_HAZARDS = [
  {
    id: 'HAZ-201',
    name: 'Flooded Underpass (Demo)',
    type: 'Blocked Road',
    severity: 'Critical',
    lat: 30.3195,
    lng: 78.0372,
    radiusMeters: 220,
    active: true,
    notes: 'Simulated impassable waterlogging',
  },
  {
    id: 'HAZ-202',
    name: 'Downed Power Lines (Demo)',
    type: 'Electrical Hazard',
    severity: 'High',
    lat: 30.3134,
    lng: 78.0398,
    radiusMeters: 180,
    active: true,
    notes: 'Simulated high-penalty hazard zone',
  },
  {
    id: 'HAZ-203',
    name: 'Landslide Debris (Demo)',
    type: 'Blocked Road',
    severity: 'Medium',
    lat: 30.3264,
    lng: 78.0289,
    radiusMeters: 160,
    active: false,
    notes: 'Cleared in simulation log',
  },
]

export const DEMO_MISSIONS = [
  {
    id: 'MSN-001',
    name: 'Sector A Evacuation (Demo)',
    destination: 'VIC-101 (30.3248, 78.0412)',
    priority: 'Critical',
    status: 'Active',
    assignedTeam: 'Team Alpha',
    estimatedDistanceKm: 1.85,
    createdDate: '2026-12-26 09:20',
  },
  {
    id: 'MSN-002',
    name: 'Clinic Supply & Extraction (Demo)',
    destination: 'VIC-102 (30.3112, 78.0485)',
    priority: 'High',
    status: 'Active',
    assignedTeam: 'Team Bravo',
    estimatedDistanceKm: 2.35,
    createdDate: '2026-12-26 09:40',
  },
  {
    id: 'MSN-003',
    name: 'Bridge East Recovery (Demo)',
    destination: 'VIC-103 (30.3075, 78.0218)',
    priority: 'Medium',
    status: 'Completed',
    assignedTeam: 'Team Alpha',
    estimatedDistanceKm: 1.45,
    createdDate: '2026-12-26 08:45',
  },
]

export const OBSTACLE_TYPES = [
  'Blocked Road',
  'Building Collapse',
  'Flooded Area',
  'Restricted Area',
]

export const HAZARD_ZONE_TYPES = [
  'Flood Zone',
  'Fire Zone',
  'Structural Danger Zone',
  'Restricted Zone',
]

export const DEFAULT_SETTINGS = {
  theme: 'dark',
  mapStyle: 'standard',
  defaultZoom: 14,
  showHazardRadius: true,
  defaultStrategy: 'balanced',
  defaultAlgorithm: 'astar',
  compactTables: false,
  showDemoBanner: true,
}

export const DEMO_STORAGE_KEY = 'sar_planner_phase3_demo_v1'
