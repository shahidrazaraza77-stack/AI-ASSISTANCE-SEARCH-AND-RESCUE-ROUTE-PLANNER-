import { Suspense, lazy, useEffect, useState } from 'react'
import {
  AlertTriangle,
  ArrowRight,
  Compass,
  Globe2,
  Navigation,
  Play,
  Radio,
  Satellite,
  Shield,
  ShieldCheck,
  TrendingUp,
  Users,
} from 'lucide-react'
import { LoadingState } from '../components/TacticalUI.jsx'
import {
  checkBackendHealth,
  fetchHazardEvents,
  fetchHazards,
  fetchMissions,
  fetchTeams,
} from '../services/api.js'

const OrbitGlobe3D = lazy(() => import('../components/OrbitGlobe3D.jsx'))

const DEMO_HERO_TEAMS = [
  { id: 'sim-1', name: 'Simulated Staging (Bhopal)', latitude: 23.2548, longitude: 77.4883, status: 'Simulated' },
  { id: 'sim-2', name: 'Simulated Staging (Dehradun)', latitude: 30.3165, longitude: 78.0322, status: 'Simulated' },
]

const DEMO_HERO_VICTIMS = [
  { id: 'sim-v1', identifier: 'Demo Sector A', latitude: 23.2533, longitude: 77.486, priority: 'High', status: 'Simulated' },
  { id: 'sim-v2', identifier: 'Demo Sector B', latitude: 30.321, longitude: 78.0355, priority: 'Critical', status: 'Simulated' },
]

const DEMO_HERO_HAZARDS = [
  { id: 'sim-h1', hazard_type: 'Simulated Hazard Marker', latitude: 26.85, longitude: 80.95, severity: 'High', radius: 200 },
]

export default function HeroSection({ onEnterDashboard, isTransitioning }) {
  const [telemetry, setTelemetry] = useState({
    online: false,
    hazards: 0,
    teams: 0,
    missions: 0,
    events: 0,
  })
  const [liveTeams, setLiveTeams] = useState(DEMO_HERO_TEAMS)
  const [liveHazards, setLiveHazards] = useState(DEMO_HERO_HAZARDS)

  useEffect(() => {
    const controller = new AbortController()
    Promise.all([
      checkBackendHealth(controller.signal),
      fetchTeams().catch(() => []),
      fetchHazards().catch(() => []),
      fetchHazardEvents(true).catch(() => []),
      fetchMissions().catch(() => []),
    ]).then(([health, t, h, ev, m]) => {
      setTelemetry({
        online: health?.status === 'online',
        hazards: h.length + ev.length,
        teams: t.length,
        missions: m.filter((x) => x.status === 'Active').length,
        events: ev.length,
      })
      if (t.length > 0) setLiveTeams(t)
      if (h.length > 0 || ev.length > 0) setLiveHazards([...h, ...ev])
    })
    return () => controller.abort()
  }, [])

  const scrollToMission = () => {
    const el = document.getElementById('mission')
    if (el) el.scrollIntoView({ behavior: 'smooth' })
  }

  return (
    <section id="hero" className="landing-hero">
      <div className="orbit-container">
        <div className="landing-hero-3col">
          {/* Left Copy & CTA */}
          <div>
            <div className="landing-eyebrow">
              <Satellite size={13} />
              GLOBAL DISASTER INTELLIGENCE PLATFORM
            </div>

            <h1 className="landing-h1">
              SEE THE WORLD.
              <span className="landing-h1-accent">SAVE LIVES.</span>
            </h1>

            <p className="landing-lead">
              An intelligent geospatial decision-support platform designed to coordinate
              rescue teams, analyze disaster risks and identify safer routes through
              real-world road networks.
            </p>

            <div className="landing-cta-row">
              <button
                type="button"
                className="btn btn-primary landing-cta-glow"
                onClick={onEnterDashboard}
              >
                ENTER COMMAND CENTER
                <ArrowRight size={15} />
              </button>
              <button
                type="button"
                className="btn btn-ghost"
                onClick={scrollToMission}
              >
                <Play size={14} />
                EXPLORE THE MISSION
              </button>
            </div>

            <div className="landing-indicators-bar">
              <div className="landing-indicator-col">
                <Satellite size={18} color="#38bdf8" />
                <span>GLOBAL MONITORING</span>
              </div>
              <div className="landing-indicator-col">
                <Globe2 size={18} color="#38bdf8" />
                <span>GEOSPATIAL INTELLIGENCE</span>
              </div>
              <div className="landing-indicator-col">
                <Navigation size={18} color="#38bdf8" />
                <span>RISK-AWARE ROUTING</span>
              </div>
              <div className="landing-indicator-col">
                <Users size={18} color="#38bdf8" />
                <span>RESCUE COORDINATION</span>
              </div>
            </div>
          </div>

          {/* Center 3D Earth + Holographic Pedestal */}
          <div className={`landing-globe-stage ${isTransitioning ? 'glow-boost' : ''}`}>
            <Suspense fallback={<LoadingState message="Loading 3D Earth Visualization..." />}>
              <OrbitGlobe3D
                variant="hero"
                teams={liveTeams}
                victims={DEMO_HERO_VICTIMS}
                hazards={liveHazards}
              />
            </Suspense>

            <div className="hologram-pedestal" aria-hidden="true">
              <div className="hologram-ring r1" />
              <div className="hologram-ring r2" />
              <div className="hologram-ring r3" />
            </div>
          </div>

          {/* Right Telemetry & India Focus Column */}
          <div className="landing-right-col">
            <div className="landing-telemetry-card">
              <div className="landing-telemetry-head">
                <span
                  style={{
                    width: '8px',
                    height: '8px',
                    borderRadius: '50%',
                    background: telemetry.online ? '#22c55e' : '#f59e0b',
                  }}
                />
                <span>{telemetry.online ? 'LIVE MONITORING' : 'SYSTEM TELEMETRY'}</span>
              </div>

              <div className="landing-telemetry-row">
                <span className="landing-telemetry-row-left">
                  <Satellite size={15} color="#38bdf8" />
                  <span>Data Sources</span>
                </span>
                <strong className="mono" style={{ color: '#22d3ee' }}>4</strong>
              </div>
              <div className="landing-telemetry-row">
                <span className="landing-telemetry-row-left">
                  <AlertTriangle size={15} color="#f59e0b" />
                  <span>Hazards</span>
                </span>
                <strong className="mono" style={{ color: '#f59e0b' }}>{telemetry.hazards}</strong>
              </div>
              <div className="landing-telemetry-row">
                <span className="landing-telemetry-row-left">
                  <Shield size={15} color="#22c55e" />
                  <span>Rescue Teams</span>
                </span>
                <strong className="mono" style={{ color: '#22c55e' }}>{telemetry.teams}</strong>
              </div>
              <div className="landing-telemetry-row">
                <span className="landing-telemetry-row-left">
                  <Users size={15} color="#38bdf8" />
                  <span>Active Missions</span>
                </span>
                <strong className="mono" style={{ color: '#38bdf8' }}>{telemetry.missions}</strong>
              </div>
            </div>

            <div className="landing-telemetry-card">
              <div className="landing-telemetry-head" style={{ justifyContent: 'space-between' }}>
                <span>INDIA FOCUS</span>
                <Compass size={14} color="#22d3ee" />
              </div>
              <div className="india-focus-box">
                <svg viewBox="0 0 180 160" width="140" height="130" aria-label="India Sector Focus">
                  <path
                    d="M72 16 L90 12 L106 24 L100 42 L118 48 L142 46 L156 58 L144 74 L126 70 L118 88 L98 110 L82 146 L70 142 L64 114 L46 92 L36 74 L48 56 L58 34 Z"
                    fill="rgba(34, 211, 238, 0.14)"
                    stroke="#22d3ee"
                    strokeWidth="1.8"
                  />
                  <circle cx="88" cy="40" r="3.5" fill="#22d3ee" />
                  <circle cx="78" cy="76" r="3.5" fill="#f59e0b" />
                  <line x1="88" y1="40" x2="78" y2="76" stroke="#38bdf8" strokeWidth="1" strokeDasharray="3 3" />
                </svg>
                <span
                  className="mono"
                  style={{
                    position: 'absolute',
                    bottom: '6px',
                    right: '8px',
                    fontSize: '0.62rem',
                    color: '#7dd3fc',
                  }}
                >
                  22.5°N 78.9°E
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* Bottom 4-Column Telemetry Strip */}
        <div className="landing-bottom-bar">
          <div className="landing-bottom-item">
            <div className="landing-bottom-icon">
              <Globe2 size={16} />
            </div>
            <div>
              <div className="landing-bottom-title">REAL-TIME INTELLIGENCE</div>
              <div className="landing-bottom-sub" style={{ color: telemetry.online ? '#22c55e' : '#f59e0b' }}>
                ● {telemetry.online ? 'API Connected' : 'Local Preview'}
              </div>
            </div>
          </div>

          <div className="landing-bottom-item">
            <div className="landing-bottom-icon">
              <Radio size={16} />
            </div>
            <div>
              <div className="landing-bottom-title">MULTI-SOURCE DATA</div>
              <div className="landing-bottom-sub">Open-Meteo</div>
            </div>
          </div>

          <div className="landing-bottom-item">
            <div className="landing-bottom-icon">
              <TrendingUp size={16} />
            </div>
            <div>
              <div className="landing-bottom-title">OPTIMIZED ROUTES</div>
              <div className="landing-bottom-sub">Risk-Aware A* / Dijkstra</div>
            </div>
          </div>

          <div className="landing-bottom-item">
            <div className="landing-bottom-icon">
              <ShieldCheck size={16} />
            </div>
            <div>
              <div className="landing-bottom-title">FASTER RESPONSE</div>
              <div className="landing-bottom-sub">A Safer Tomorrow</div>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
