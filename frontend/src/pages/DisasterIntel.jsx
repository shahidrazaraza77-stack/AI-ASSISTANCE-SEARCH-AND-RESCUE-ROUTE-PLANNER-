import { useCallback, useEffect, useState } from 'react'
import { Bell, Radio, RefreshCw, ShieldAlert, Users } from 'lucide-react'
import * as api from '../services/api.js'
import StatCard from '../components/StatCard.jsx'

export default function DisasterIntel({ rescueTeam, onEventsUpdated }) {
  const [sources, setSources] = useState([])
  const [events, setEvents] = useState([])
  const [roadRisks, setRoadRisks] = useState([])
  const [alerts, setAlerts] = useState([])
  const [coordination, setCoordination] = useState(null)
  const [busy, setBusy] = useState(false)
  const [statusMsg, setStatusMsg] = useState('')
  const [error, setError] = useState('')

  const loadIntel = useCallback(async () => {
    try {
      const [s, e, rr, a] = await Promise.all([
        api.fetchDisasterSources(),
        api.fetchHazardEvents(true),
        api.fetchRoadRisks(),
        api.fetchAlerts(),
      ])
      setSources(s)
      setEvents(e)
      setRoadRisks(rr)
      setAlerts(a)
      onEventsUpdated?.(e)
    } catch (err) {
      setError(err.message || 'Failed to load disaster intelligence.')
    }
  }, [onEventsUpdated])

  useEffect(() => {
    loadIntel()
  }, [loadIntel])

  const handleSyncAndProcess = async () => {
    setBusy(true)
    setError('')
    try {
      const lat = rescueTeam ? rescueTeam.latitude : 30.3165
      const lng = rescueTeam ? rescueTeam.longitude : 78.0322
      const syncRes = await api.triggerDisasterSync({ latitude: lat, longitude: lng })
      const procRes = await api.processHazardEvents()
      const riskRes = await api.calculateRoadRisks()
      setStatusMsg(
        `Sync: +${syncRes.observations_added} observations • Events: +${procRes.events_created} • RoadRisks: ${riskRes.risks_calculated} (${riskRes.blocked_edges} blocked)`,
      )
      await loadIntel()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const handleConfirmBlocked = async (eventId) => {
    setError('')
    try {
      await api.confirmHazardBlocked(eventId)
      await api.calculateRoadRisks()
      await loadIntel()
    } catch (err) {
      setError(err.message)
    }
  }

  const handleMonitorReroute = async () => {
    setBusy(true)
    setError('')
    try {
      const res = await api.monitorMissionsReroute()
      setStatusMsg(
        `Checked ${res.missions_checked} active missions • Rerouted: ${res.rerouted_missions} • Alerts: ${res.alerts_created}`,
      )
      await loadIntel()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const handleCoordinate = async () => {
    setBusy(true)
    setError('')
    try {
      const res = await api.assignTeamCoordination('balanced', false)
      setCoordination(res)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const handleAckAlert = async (id) => {
    try {
      await api.acknowledgeAlert(id)
      await loadIntel()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <>
      <div className="section-header">
        <div>
          <h2>Disaster Intelligence &amp; Coordination</h2>
          <p className="section-subtitle">
            Automated feeds, hazard normalization, road-risk scoring, auto-reroute alerts, and multi-team assignment
          </p>
        </div>
        <div style={{ display: 'flex', gap: '0.55rem', flexWrap: 'wrap' }}>
          <button type="button" className="btn btn-primary" onClick={handleSyncAndProcess} disabled={busy}>
            <RefreshCw size={15} />
            {busy ? 'Processing...' : 'Sync Feeds & Process Hazards'}
          </button>
          <button type="button" className="btn btn-ghost" onClick={handleMonitorReroute} disabled={busy}>
            <Bell size={15} />
            Monitor Active Missions
          </button>
          <button type="button" className="btn btn-ghost" onClick={handleCoordinate} disabled={busy}>
            <Users size={15} />
            Coordinate Teams
          </button>
        </div>
      </div>

      {statusMsg && (
        <div className="notice-box" style={{ color: '#22d3ee' }}>
          {statusMsg}
        </div>
      )}
      {error && <div className="form-error">{error}</div>}

      <section className="stats-grid">
        <StatCard title="Data Sources" value={sources.length} icon={Radio} tone="cyan" />
        <StatCard title="Active Hazard Events" value={events.length} icon={ShieldAlert} tone="orange" />
        <StatCard title="Scored Road Risks" value={roadRisks.length} icon={ShieldAlert} tone="red" />
        <StatCard
          title="Unacknowledged Alerts"
          value={alerts.filter((a) => !a.is_acknowledged).length}
          icon={Bell}
          tone="blue"
        />
      </section>

      <section className="two-col-grid">
        <div className="panel">
          <h3 className="panel-title" style={{ marginBottom: '0.75rem' }}>
            External Data Sources
          </h3>
          <div className="table-wrap">
            <table className="compact">
              <thead>
                <tr>
                  <th>Source</th>
                  <th>Status</th>
                  <th>Obs.</th>
                  <th>Last Sync</th>
                </tr>
              </thead>
              <tbody>
                {sources.map((s) => (
                  <tr key={s.id}>
                    <td>{s.display_name}</td>
                    <td>
                      <span className={`badge ${s.last_status === 'success' ? 'badge-low' : s.last_status === 'unconfigured' ? 'badge-medium' : 'badge-high'}`}>
                        {s.last_status}
                      </span>
                    </td>
                    <td>{s.observations_count}</td>
                    <td>{s.last_sync_at ? new Date(s.last_sync_at).toLocaleTimeString() : 'Never'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="panel">
          <h3 className="panel-title" style={{ marginBottom: '0.75rem' }}>
            Rescue Alerts ({alerts.length})
          </h3>
          {alerts.length === 0 ? (
            <div className="notice-box">No active alerts generated.</div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
              {alerts.slice(0, 6).map((a) => (
                <div key={a.id} className="notice-box" style={{ padding: '0.6rem 0.75rem' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <strong>{a.title}</strong>
                    {!a.is_acknowledged ? (
                      <button type="button" className="btn btn-ghost btn-sm" onClick={() => handleAckAlert(a.id)}>
                        Acknowledge
                      </button>
                    ) : (
                      <span className="badge badge-low">Acknowledged</span>
                    )}
                  </div>
                  <span style={{ fontSize: '0.78rem', color: '#cbd5e1' }}>{a.message}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </section>

      <div className="panel">
        <h3 className="panel-title" style={{ marginBottom: '0.75rem' }}>
          Normalized Hazard Events ({events.length})
        </h3>
        {events.length === 0 ? (
          <div className="notice-box">No active hazard events. Sync feeds to process observations.</div>
        ) : (
          <div className="table-wrap">
            <table className="compact">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Type</th>
                  <th>Source</th>
                  <th>Severity</th>
                  <th>Classification</th>
                  <th>Matched Edges</th>
                  <th>Observed</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {events.map((ev) => (
                  <tr key={ev.id}>
                    <td><strong>#{ev.id}</strong></td>
                    <td>{ev.hazard_type}</td>
                    <td>{ev.source_name}</td>
                    <td><span className={`badge badge-${ev.severity.toLowerCase()}`}>{ev.severity}</span></td>
                    <td>
                      <span className={`badge ${ev.status === 'CONFIRMED BLOCKED' ? 'badge-critical' : ev.status === 'POTENTIALLY AFFECTED' ? 'badge-high' : 'badge-medium'}`}>
                        {ev.status}
                      </span>
                    </td>
                    <td>{ev.affected_edge_ids?.length || 0}</td>
                    <td>{new Date(ev.observed_at).toLocaleString()}</td>
                    <td>
                      {ev.status !== 'CONFIRMED BLOCKED' && (
                        <button type="button" className="btn btn-danger btn-sm" onClick={() => handleConfirmBlocked(ev.id)}>
                          Confirm Blocked
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {coordination && (
        <div className="panel">
          <h3 className="panel-title" style={{ marginBottom: '0.5rem' }}>
            Multi-Team Coordination Assignments ({coordination.assignments.length})
          </h3>
          <p className="section-subtitle" style={{ marginBottom: '0.75rem' }}>{coordination.note}</p>
          {coordination.assignments.length === 0 ? (
            <div className="notice-box">No available team-to-victim assignments could be formed.</div>
          ) : (
            <div className="table-wrap">
              <table className="compact">
                <thead>
                  <tr>
                    <th>Team</th>
                    <th>Victim</th>
                    <th>Priority</th>
                    <th>Engine</th>
                    <th>Distance</th>
                    <th>Total Cost</th>
                  </tr>
                </thead>
                <tbody>
                  {coordination.assignments.map((a) => (
                    <tr key={`${a.team_id}-${a.victim_id}`}>
                      <td>{a.team_name} (#{a.team_id})</td>
                      <td>{a.victim_identifier} (#{a.victim_id})</td>
                      <td><span className={`badge badge-${a.victim_priority.toLowerCase()}`}>{a.victim_priority}</span></td>
                      <td>{a.routing_engine}</td>
                      <td>{a.distance_m.toFixed(1)} m</td>
                      <td>{a.total_cost.toFixed(1)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </>
  )
}
