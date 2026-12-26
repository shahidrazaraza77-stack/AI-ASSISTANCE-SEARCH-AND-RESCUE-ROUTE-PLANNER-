import { Suspense, lazy } from 'react'
import {
  Activity,
  AlertTriangle,
  ClipboardList,
  Database,
  Globe2,
  Map,
  Navigation,
  Radio,
  Shield,
  Users,
} from 'lucide-react'
import MissionTable from '../components/MissionTable.jsx'
import {
  EmptyState,
  LoadingState,
  SectionHeader,
  StatusIndicator,
  TacticalCard,
  TelemetryPanel,
} from '../components/TacticalUI.jsx'
import VictimTable from '../components/VictimTable.jsx'

const OrbitGlobe3D = lazy(() => import('../components/OrbitGlobe3D.jsx'))

export default function Overview({
  teams = [],
  victims = [],
  obstacles = [],
  hazards = [],
  hazardEvents = [],
  missions = [],
  routeHistory = [],
  backendHealth,
  settings,
  onNavigate,
  onSeedDemoData,
  isBusy,
}) {
  const activeMissions = missions.filter((m) => m.status === 'Active').length
  const availableTeams = teams.filter((t) => t.status === 'Available').length
  const rescuedVictims = victims.filter((v) => v.status === 'Rescued').length
  const pendingRescues = victims.filter((v) => v.status !== 'Rescued').length
  const activeHazardsCount =
    obstacles.filter((o) => o.is_active).length +
    hazards.filter((h) => h.is_active).length +
    hazardEvents.length
  const isOnline = backendHealth?.status === 'online'

  const isEmptyDb =
    teams.length === 0 &&
    victims.length === 0 &&
    obstacles.length === 0 &&
    hazards.length === 0 &&
    missions.length === 0

  const telemetryItems = [
    {
      label: 'ORBITAL API LINK',
      value: isOnline ? 'ONLINE' : 'OFFLINE',
      sub: backendHealth?.message || 'FastAPI + SQLite',
      icon: Radio,
      tone: isOnline ? 'green' : 'crimson',
    },
    {
      label: 'ACTIVE MISSIONS',
      value: activeMissions,
      sub: `${missions.length} total logged`,
      icon: ClipboardList,
      tone: 'steel',
    },
    {
      label: 'AVAILABLE TEAMS',
      value: `${availableTeams}/${teams.length}`,
      sub: 'Ready for dispatch',
      icon: Shield,
      tone: 'tactical',
    },
    {
      label: 'PENDING VICTIMS',
      value: pendingRescues,
      sub: `${rescuedVictims} rescued of ${victims.length}`,
      icon: Users,
      tone: pendingRescues > 0 ? 'amber' : 'green',
    },
    {
      label: 'HAZARD EVENTS',
      value: activeHazardsCount,
      sub: `${hazardEvents.length} intel • ${hazards.length} zones`,
      icon: AlertTriangle,
      tone: activeHazardsCount > 0 ? 'crimson' : 'tactical',
    },
    {
      label: 'RECORDED ROUTES',
      value: routeHistory.length,
      sub: 'A* & Dijkstra runs',
      icon: Activity,
      tone: 'steel',
    },
  ]

  return (
    <>
      <SectionHeader
        title="Satellite Intelligence Overview"
        subtitle="ORBIT RESCUE • 3D GEOSPATIAL REFERENCE & LIVE SQLITE TELEMETRY"
        actions={
          <>
            {isEmptyDb && (
              <button
                type="button"
                className="btn btn-ghost"
                onClick={onSeedDemoData}
                disabled={isBusy}
              >
                <Database size={15} />
                Seed Demo Scenario
              </button>
            )}
            <button
              type="button"
              className="btn btn-ghost"
              onClick={() => onNavigate('map')}
            >
              <Map size={15} />
              Live Rescue Map
            </button>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => onNavigate('planner')}
            >
              <Navigation size={15} />
              Plan Rescue Route
            </button>
          </>
        }
      />

      <TelemetryPanel items={telemetryItems} />

      <section className="orbit-hero-grid">
        <div className="orbit-globe-card">
          <div className="orbit-globe-overlay-top">
            <span className="orbit-hud-pill">
              <Globe2 size={13} />
              INDIA SECTOR • 22.5°N 78.9°E
            </span>
            <span className="orbit-hud-pill" style={{ color: 'var(--text-secondary)' }}>
              3D REFERENCE GLOBE (NOT LIVE IMAGERY)
            </span>
          </div>

          <Suspense fallback={<LoadingState message="Initializing 3D Satellite Globe..." />}>
            <OrbitGlobe3D
              teams={teams}
              victims={victims}
              hazards={hazards}
              hazardEvents={hazardEvents}
              missions={missions}
            />
          </Suspense>

          <div className="orbit-globe-overlay-bottom">
            <div className="orbit-hud-pill" style={{ color: 'var(--text-secondary)' }}>
              <span className="legend-dot" style={{ background: '#22c55e' }} />Teams ({teams.length})
              <span className="legend-dot" style={{ background: '#f59e0b', marginLeft: '0.5rem' }} />Victims ({victims.length})
              <span className="legend-dot" style={{ background: '#ef4444', marginLeft: '0.5rem' }} />Hazards ({hazardEvents.length + hazards.length})
              <span className="legend-dot" style={{ background: '#38bdf8', marginLeft: '0.5rem' }} />Missions ({missions.length})
            </div>
            <span className="orbit-hud-pill" style={{ color: 'var(--text-muted)' }}>
              DRAG TO ROTATE • SCROLL TO ZOOM
            </span>
          </div>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.1rem' }}>
          <TacticalCard
            title="Rescue Team Readiness"
            action={
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={() => onNavigate('teams')}
              >
                Manage Teams
              </button>
            }
          >
            {teams.length === 0 ? (
              <EmptyState message="No rescue teams registered." />
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.55rem' }}>
                {teams.slice(0, 4).map((t) => (
                  <div
                    key={t.id}
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      padding: '0.55rem 0.72rem',
                      background: 'rgba(8, 15, 31, 0.75)',
                      border: '1px solid var(--border-subtle)',
                      borderRadius: 'var(--radius-sm)',
                    }}
                  >
                    <div>
                      <div style={{ fontSize: '0.82rem', fontWeight: 600 }}>{t.name}</div>
                      <div className="mono" style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>
                        {t.latitude.toFixed(4)}, {t.longitude.toFixed(4)} • {t.team_type || 'General'}
                      </div>
                    </div>
                    <StatusIndicator label={t.status} tone={t.status} />
                  </div>
                ))}
              </div>
            )}
          </TacticalCard>

          <TacticalCard
            title="Recent Hazard Events"
            action={
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={() => onNavigate('intel')}
              >
                Disaster Intel
              </button>
            }
          >
            {hazardEvents.length === 0 ? (
              <EmptyState message="No active hazard events. Sync feeds in Disaster Intel." />
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                {hazardEvents.slice(0, 3).map((ev) => (
                  <div
                    key={ev.id}
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      padding: '0.5rem 0.7rem',
                      background: 'rgba(8, 15, 31, 0.75)',
                      border: '1px solid var(--border-subtle)',
                      borderRadius: 'var(--radius-sm)',
                    }}
                  >
                    <div>
                      <div style={{ fontSize: '0.8rem', fontWeight: 600 }}>
                        {ev.hazard_type} ({ev.status})
                      </div>
                      <div className="mono" style={{ fontSize: '0.68rem', color: 'var(--text-muted)' }}>
                        {ev.source_name} • {ev.latitude.toFixed(3)}, {ev.longitude.toFixed(3)}
                      </div>
                    </div>
                    <StatusIndicator label={ev.severity} tone={ev.severity} />
                  </div>
                ))}
              </div>
            )}
          </TacticalCard>
        </div>
      </section>

      <section className="two-col-grid">
        <TacticalCard
          title="Active Missions"
          action={
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={() => onNavigate('missions')}
            >
              Mission Control
            </button>
          }
        >
          <MissionTable
            missions={missions.slice(0, 4)}
            teams={teams}
            compact={settings.compactTables}
          />
        </TacticalCard>

        <TacticalCard
          title="Victim Priority Queue"
          action={
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={() => onNavigate('victims')}
            >
              Victim Registry
            </button>
          }
        >
          <VictimTable
            victims={victims.slice(0, 4)}
            compact={settings.compactTables}
          />
        </TacticalCard>
      </section>
    </>
  )
}
