import { AlertTriangle, Compass, Route, Users } from 'lucide-react'

export default function MissionSection() {
  return (
    <section id="mission" className="landing-section">
      <div className="orbit-container">
        <div className="landing-section-label">MISSION OVERVIEW</div>
        <h2 className="landing-section-title">
          INTELLIGENCE THAT MOVES RESCUE FORWARD.
        </h2>
        <p className="landing-lead" style={{ marginBottom: 0 }}>
          During disasters, teams need accurate geographic information, safer routes,
          hazard awareness and coordinated deployment.
        </p>

        <div className="landing-mission-grid">
          <div className="landing-glass-card">
            <div className="landing-cap-num">OPERATIONAL CHALLENGE</div>
            <h3 style={{ fontSize: '1.1rem', marginBottom: '0.65rem' }}>
              Fragmented Spatial Awareness Under Crisis Conditions
            </h3>
            <p style={{ fontSize: '0.9rem', color: '#cbd5e1', lineHeight: 1.6 }}>
              Emergency coordinators often face disconnected victim reports, changing road
              conditions, and unverified hazard zones without a unified road-network
              planning view.
            </p>
            <div style={{ display: 'flex', gap: '1rem', marginTop: '1.1rem', fontSize: '0.76rem', color: '#94a3b8' }}>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.35rem' }}>
                <AlertTriangle size={14} color="#f59e0b" />
                Blocked corridors
              </span>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.35rem' }}>
                <Users size={14} color="#ef4444" />
                Multi-victim priority
              </span>
            </div>
          </div>

          <div className="landing-glass-card">
            <div className="landing-cap-num">ORBIT RESCUE ARCHITECTURE</div>
            <h3 style={{ fontSize: '1.1rem', marginBottom: '0.65rem' }}>
              Unified Geospatial Decision-Support Platform
            </h3>
            <p style={{ fontSize: '0.9rem', color: '#cbd5e1', lineHeight: 1.6 }}>
              ORBIT RESCUE combines road-network analysis, hazard intelligence and
              rescue-team coordination in one geospatial decision-support platform built
              for transparent, verifiable route planning.
            </p>
            <div style={{ display: 'flex', gap: '1rem', marginTop: '1.1rem', fontSize: '0.76rem', color: '#94a3b8' }}>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.35rem' }}>
                <Route size={14} color="#22d3ee" />
                A* &amp; Dijkstra road graphs
              </span>
              <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.35rem' }}>
                <Compass size={14} color="#22c55e" />
                India PBF + OSMnx + Grid
              </span>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
