import { RotateCcw } from 'lucide-react'
import { API_BASE_URL } from '../services/api.js'

export default function Settings({
  settings,
  onUpdateSettings,
  onResetSettings,
}) {
  return (
    <>
      <div className="section-header">
        <div>
          <h2>Settings</h2>
          <p className="section-subtitle">
            Configure map, display, route defaults, and inspect environment configuration
          </p>
        </div>
        <button type="button" className="btn btn-ghost" onClick={onResetSettings}>
          <RotateCcw size={15} />
          Reset Defaults
        </button>
      </div>

      <section className="two-col-grid">
        <div className="panel">
          <h3 className="panel-title" style={{ marginBottom: '1rem' }}>
            Map &amp; Display Preferences
          </h3>
          <div className="form-grid">
            <div className="form-field">
              <label htmlFor="set-theme">Color Theme</label>
              <select
                id="set-theme"
                className="select"
                value={settings.theme || 'dark'}
                onChange={(e) => onUpdateSettings({ theme: e.target.value })}
              >
                <option value="dark">Dark (Space Command)</option>
                <option value="light">Light (Daylight Ops)</option>
              </select>
            </div>

            <div className="form-field">
              <label htmlFor="set-map-style">Default Map Layer</label>
              <select
                id="set-map-style"
                className="select"
                value={settings.mapStyle}
                onChange={(e) => onUpdateSettings({ mapStyle: e.target.value })}
              >
                <option value="standard">OpenStreetMap Standard</option>
                <option value="topo">OpenTopoMap</option>
              </select>
            </div>

            <div className="form-field">
              <label htmlFor="set-zoom">Default Map Zoom ({settings.defaultZoom})</label>
              <input
                id="set-zoom"
                type="range"
                min="12"
                max="16"
                value={settings.defaultZoom}
                onChange={(e) =>
                  onUpdateSettings({ defaultZoom: Number(e.target.value) })
                }
              />
            </div>

            <label style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.86rem' }}>
              <input
                type="checkbox"
                checked={settings.showHazardRadius}
                onChange={(e) =>
                  onUpdateSettings({ showHazardRadius: e.target.checked })
                }
              />
              Show hazard radius overlays on map
            </label>

            <label style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.86rem' }}>
              <input
                type="checkbox"
                checked={settings.compactTables}
                onChange={(e) =>
                  onUpdateSettings({ compactTables: e.target.checked })
                }
              />
              Use compact table row density
            </label>

            <label style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.86rem' }}>
              <input
                type="checkbox"
                checked={settings.showDemoBanner}
                onChange={(e) =>
                  onUpdateSettings({ showDemoBanner: e.target.checked })
                }
              />
              Display simulation notice banner
            </label>
          </div>
        </div>

        <div className="panel">
          <h3 className="panel-title" style={{ marginBottom: '1rem' }}>
            Route Defaults &amp; Application Config
          </h3>
          <div className="form-grid">
            <div className="form-field">
              <label htmlFor="set-strategy">Default Route Strategy</label>
              <select
                id="set-strategy"
                className="select"
                value={settings.defaultStrategy}
                onChange={(e) =>
                  onUpdateSettings({ defaultStrategy: e.target.value })
                }
              >
                <option value="shortest">Shortest Route</option>
                <option value="safest">Safest Available Route</option>
                <option value="balanced">Balanced Route</option>
              </select>
            </div>

            <div className="form-field">
              <label htmlFor="set-algo">Default Pathfinding Algorithm</label>
              <select
                id="set-algo"
                className="select"
                value={settings.defaultAlgorithm}
                onChange={(e) =>
                  onUpdateSettings({ defaultAlgorithm: e.target.value })
                }
              >
                <option value="astar">A* Search</option>
                <option value="dijkstra">Dijkstra Comparison</option>
              </select>
            </div>

            <div className="notice-box">
              <strong>Configured API Base URL</strong>
              <code>{API_BASE_URL}</code>
              <span style={{ fontSize: '0.78rem', color: '#94a3b8' }}>
                Configured via <code>VITE_API_BASE_URL</code> environment variable.
              </span>
            </div>
          </div>
        </div>
      </section>
    </>
  )
}
