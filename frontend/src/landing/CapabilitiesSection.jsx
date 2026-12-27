const CAPABILITIES = [
  {
    num: '01',
    title: 'Intelligent Route Planning',
    desc: 'Custom heapq-based A* and independent Dijkstra algorithms operating directly on directed OpenStreetMap road-network graphs.',
  },
  {
    num: '02',
    title: 'Risk-Aware Navigation',
    desc: 'Configurable shortest, balanced, and safest modeled strategies using PyProj metric buffers and Shapely road-edge risk penalties.',
  },
  {
    num: '03',
    title: 'Disaster Intelligence',
    desc: 'Live Open-Meteo weather ingestion alongside configurable adapters for NASA FIRMS, IMD, and NRSC Bhuvan/NDEM (unconfigured feeds clearly flagged).',
  },
  {
    num: '04',
    title: 'Rescue Team Coordination',
    desc: 'Manage rescue teams, session-based browser GPS updates, victims, priorities, and SQLite-backed mission lifecycles.',
  },
  {
    num: '05',
    title: 'Automatic Rerouting',
    desc: 'Re-evaluates active mission paths when monitored road risks or confirmed blocked edges affect them, generating operator alerts.',
  },
  {
    num: '06',
    title: 'Multi-Region Geospatial Data',
    desc: 'Two-pass streaming PyOsmium extraction from India-wide OSM PBF data into atomic GraphML regional caches with coverage validation.',
  },
]

export default function CapabilitiesSection() {
  return (
    <section id="capabilities" className="landing-section">
      <div className="orbit-container">
        <div className="landing-section-label">CORE CAPABILITIES</div>
        <h2 className="landing-section-title">
          ENGINEERED FOR TRANSPARENT RESCUE OPERATIONS.
        </h2>

        <div className="landing-cap-grid">
          {CAPABILITIES.map((cap) => (
            <article key={cap.num} className="landing-glass-card">
              <div className="landing-cap-num">{cap.num}</div>
              <h3 style={{ fontSize: '1.05rem', marginBottom: '0.55rem' }}>
                {cap.title}
              </h3>
              <p style={{ fontSize: '0.86rem', color: '#cbd5e1', lineHeight: 1.58 }}>
                {cap.desc}
              </p>
            </article>
          ))}
        </div>
      </div>
    </section>
  )
}
