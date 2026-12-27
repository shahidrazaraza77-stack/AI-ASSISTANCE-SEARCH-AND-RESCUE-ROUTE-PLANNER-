const TECH_STACK = [
  {
    group: 'FRONTEND & 3D',
    items: ['React', 'Vite', 'Three.js', 'React Leaflet', 'OpenStreetMap'],
  },
  {
    group: 'BACKEND & STORAGE',
    items: ['Python', 'FastAPI', 'SQLAlchemy', 'SQLite'],
  },
  {
    group: 'GEOSPATIAL & ALGORITHMS',
    items: [
      'PyOsmium',
      'OSMnx',
      'NetworkX',
      'Shapely',
      'PyProj',
      'Custom A*',
      'Custom Dijkstra',
    ],
  },
]

export default function TechnologySection() {
  return (
    <section id="technology" className="landing-section">
      <div className="orbit-container">
        <div className="landing-section-label">VERIFIED TECHNOLOGY STACK</div>
        <h2 className="landing-section-title">
          BUILT ON OPEN GEOSPATIAL &amp; ALGORITHMIC STANDARDS.
        </h2>

        <div className="landing-tech-grid">
          {TECH_STACK.map((col) => (
            <div key={col.group} className="landing-glass-card">
              <div className="landing-cap-num">{col.group}</div>
              <div className="landing-tech-list">
                {col.items.map((item) => (
                  <span key={item} className="landing-tech-chip">
                    {item}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}
