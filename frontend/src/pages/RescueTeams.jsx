import { useState } from 'react'
import { Edit2, LocateFixed, Plus, Shield, Trash2, Users } from 'lucide-react'
import MapView from '../components/MapView.jsx'
import StatCard from '../components/StatCard.jsx'

const TEAM_TYPES = ['Medical', 'Fire', 'Disaster Response', 'General Rescue']
const TEAM_STATUSES = ['Available', 'Busy', 'Offline']

const EMPTY_FORM = {
  name: '',
  team_leader: '',
  contact_number: '',
  team_type: 'General Rescue',
  member_count: 4,
  latitude: '30.3165',
  longitude: '78.0322',
  status: 'Available',
}

function statusBadgeClass(status) {
  if (status === 'Available') return 'badge badge-low'
  if (status === 'Busy' || status === 'Deployed') return 'badge badge-high'
  if (status === 'Offline') return 'badge badge-critical'
  return 'badge badge-medium'
}

export default function RescueTeams({
  teams,
  victims,
  settings,
  onCreateTeam,
  onUpdateTeam,
  onDeleteTeam,
  onRecordTeamGps,
}) {
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('All')
  const [typeFilter, setTypeFilter] = useState('All')
  const [editingId, setEditingId] = useState(null)
  const [form, setForm] = useState(EMPTY_FORM)
  const [pickOnMap, setPickOnMap] = useState(true)
  const [gpsStatus, setGpsStatus] = useState('')
  const [error, setError] = useState('')

  const totalTeams = teams.length
  const availableCount = teams.filter((t) => t.status === 'Available').length
  const busyCount = teams.filter(
    (t) => t.status === 'Busy' || t.status === 'Deployed',
  ).length
  const offlineCount = teams.filter((t) => t.status === 'Offline').length

  const filteredTeams = teams.filter((t) => {
    const matchesSearch =
      !search.trim() ||
      t.name.toLowerCase().includes(search.trim().toLowerCase()) ||
      (t.team_leader || '').toLowerCase().includes(search.trim().toLowerCase())
    const matchesStatus = statusFilter === 'All' || t.status === statusFilter
    const matchesType = typeFilter === 'All' || t.team_type === typeFilter
    return matchesSearch && matchesStatus && matchesType
  })

  const handleShareGps = (teamId) => {
    if (!navigator.geolocation) {
      setError('Browser Geolocation API is not supported in this browser.')
      return
    }
    setError('')
    setGpsStatus('Requesting browser GPS permission...')
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        const { latitude, longitude, accuracy } = pos.coords
        const ok = await onRecordTeamGps(teamId, {
          latitude: Number(latitude.toFixed(6)),
          longitude: Number(longitude.toFixed(6)),
          accuracy_m: accuracy ? Number(accuracy.toFixed(1)) : null,
          source: 'browser_gps',
        })
        if (ok) {
          setGpsStatus(
            `Team #${teamId} GPS updated (${latitude.toFixed(5)}, ${longitude.toFixed(5)}, ±${Math.round(accuracy || 0)}m). Browser-session only.`,
          )
        } else {
          setGpsStatus('')
        }
      },
      (geoErr) => {
        setGpsStatus('')
        if (geoErr.code === 1) {
          setError('GPS permission denied by user.')
        } else if (geoErr.code === 2) {
          setError('GPS position unavailable on this device.')
        } else {
          setError('GPS location request timed out.')
        }
      },
      { enableHighAccuracy: true, timeout: 10000 },
    )
  }

  const startEdit = (team) => {
    setEditingId(team.id)
    setForm({
      name: team.name,
      team_leader: team.team_leader || '',
      contact_number: team.contact_number || '',
      team_type: team.team_type || 'General Rescue',
      member_count: team.member_count || 4,
      latitude: String(team.latitude),
      longitude: String(team.longitude),
      status: team.status || 'Available',
    })
    setError('')
  }

  const resetForm = () => {
    setEditingId(null)
    setForm(EMPTY_FORM)
    setError('')
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    const lat = Number(form.latitude)
    const lng = Number(form.longitude)
    const members = Number(form.member_count)

    if (!form.name.trim()) {
      setError('Team name is required.')
      return
    }
    if (Number.isNaN(lat) || lat < -90 || lat > 90) {
      setError('Latitude must be between -90 and 90.')
      return
    }
    if (Number.isNaN(lng) || lng < -180 || lng > 180) {
      setError('Longitude must be between -180 and 180.')
      return
    }
    if (Number.isNaN(members) || members < 1 || members > 500) {
      setError('Number of team members must be between 1 and 500.')
      return
    }

    setError('')
    const payload = {
      name: form.name.trim(),
      team_leader: form.team_leader.trim() || null,
      contact_number: form.contact_number.trim() || null,
      team_type: form.team_type,
      member_count: members,
      latitude: lat,
      longitude: lng,
      status: form.status,
    }

    if (editingId) {
      await onUpdateTeam(editingId, payload)
    } else {
      await onCreateTeam(payload)
    }
    resetForm()
  }

  const previewLat = Number(form.latitude)
  const previewLng = Number(form.longitude)
  const validPreview =
    !Number.isNaN(previewLat) &&
    !Number.isNaN(previewLng) &&
    previewLat >= -90 &&
    previewLat <= 90 &&
    previewLng >= -180 &&
    previewLng <= 180

  return (
    <>
      <div className="section-header">
        <div>
          <h2>Rescue Teams Management</h2>
          <p className="section-subtitle">
            Register, locate, and manage rescue teams in SQLite via /api/teams
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={resetForm}>
          <Plus size={16} />
          Add Rescue Team
        </button>
      </div>

      <section className="stats-grid" aria-label="Rescue Team Statistics">
        <StatCard title="Total Teams" value={totalTeams} icon={Shield} tone="blue" />
        <StatCard title="Available Teams" value={availableCount} icon={Users} tone="green" />
        <StatCard title="Busy / Deployed" value={busyCount} icon={Users} tone="orange" />
        <StatCard title="Offline Teams" value={offlineCount} icon={Users} tone="red" />
      </section>

      <div className="split-layout">
        <div className="panel">
          <div className="panel-header">
            <h3 className="panel-title">
              {editingId ? `Edit Rescue Team #${editingId}` : 'Add Rescue Team'}
            </h3>
            {editingId && (
              <button type="button" className="btn btn-ghost btn-sm" onClick={resetForm}>
                Cancel Edit
              </button>
            )}
          </div>

          <form className="form-grid" onSubmit={handleSubmit} noValidate>
            <div className="form-field">
              <label htmlFor="team-name">Team Name *</label>
              <input
                id="team-name"
                className="input"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                placeholder="e.g. Medical Unit Bravo"
              />
            </div>

            <div className="two-col-grid" style={{ gap: '0.75rem' }}>
              <div className="form-field">
                <label htmlFor="team-leader">Team Leader</label>
                <input
                  id="team-leader"
                  className="input"
                  value={form.team_leader}
                  onChange={(e) => setForm({ ...form, team_leader: e.target.value })}
                  placeholder="Leader name"
                />
              </div>
              <div className="form-field">
                <label htmlFor="team-contact">Contact Number</label>
                <input
                  id="team-contact"
                  className="input"
                  value={form.contact_number}
                  onChange={(e) => setForm({ ...form, contact_number: e.target.value })}
                  placeholder="+91-..."
                />
              </div>
            </div>

            <div className="two-col-grid" style={{ gap: '0.75rem' }}>
              <div className="form-field">
                <label htmlFor="team-type">Team Type</label>
                <select
                  id="team-type"
                  className="select"
                  value={form.team_type}
                  onChange={(e) => setForm({ ...form, team_type: e.target.value })}
                >
                  {TEAM_TYPES.map((t) => (
                    <option key={t} value={t}>{t}</option>
                  ))}
                </select>
              </div>
              <div className="form-field">
                <label htmlFor="team-members">Members</label>
                <input
                  id="team-members"
                  type="number"
                  min="1"
                  max="500"
                  className="input"
                  value={form.member_count}
                  onChange={(e) => setForm({ ...form, member_count: e.target.value })}
                />
              </div>
            </div>

            <div className="two-col-grid" style={{ gap: '0.75rem' }}>
              <div className="form-field">
                <label htmlFor="team-lat">Latitude *</label>
                <input
                  id="team-lat"
                  className="input"
                  value={form.latitude}
                  onChange={(e) => setForm({ ...form, latitude: e.target.value })}
                />
              </div>
              <div className="form-field">
                <label htmlFor="team-lng">Longitude *</label>
                <input
                  id="team-lng"
                  className="input"
                  value={form.longitude}
                  onChange={(e) => setForm({ ...form, longitude: e.target.value })}
                />
              </div>
            </div>

            <div className="form-field">
              <label htmlFor="team-status">Availability</label>
              <select
                id="team-status"
                className="select"
                value={form.status}
                onChange={(e) => setForm({ ...form, status: e.target.value })}
              >
                {TEAM_STATUSES.map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
            </div>

            <label style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', fontSize: '0.82rem' }}>
              <input
                type="checkbox"
                checked={pickOnMap}
                onChange={(e) => setPickOnMap(e.target.checked)}
              />
              Click map below to set team coordinates
            </label>

            <MapView
              teams={teams}
              victims={victims}
              destination={
                validPreview
                  ? { lat: previewLat, lng: previewLng, label: 'Team Pin Preview' }
                  : null
              }
              interactionMode={pickOnMap ? 'team' : 'view'}
              onMapClick={({ lat, lng }) =>
                setForm((prev) => ({
                  ...prev,
                  latitude: String(lat),
                  longitude: String(lng),
                }))
              }
              mapStyle={settings.mapStyle}
              zoom={13}
              height={220}
            />

            {error && <div className="form-error">{error}</div>}

            <button type="submit" className="btn btn-primary">
              <Plus size={16} />
              {editingId ? 'Save Team Changes' : 'Register Rescue Team'}
            </button>
          </form>
        </div>

        <div className="panel">
          <div className="panel-header">
            <h3 className="panel-title">Registered Rescue Teams ({filteredTeams.length})</h3>
            <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
              <input
                className="input"
                style={{ width: '170px' }}
                placeholder="Search name or leader..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
              <select
                className="select"
                style={{ width: 'auto' }}
                value={typeFilter}
                onChange={(e) => setTypeFilter(e.target.value)}
              >
                <option value="All">All Types</option>
                {TEAM_TYPES.map((t) => (
                  <option key={t} value={t}>{t}</option>
                ))}
              </select>
              <select
                className="select"
                style={{ width: 'auto' }}
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
              >
                <option value="All">All Statuses</option>
                {TEAM_STATUSES.map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
            </div>
          </div>

            {gpsStatus && (
              <div className="notice-box" style={{ marginBottom: '0.75rem', padding: '0.55rem 0.75rem', color: '#22d3ee' }}>
                {gpsStatus}
              </div>
            )}

          {filteredTeams.length === 0 ? (
            <div className="notice-box">No rescue teams match your filter.</div>
          ) : (
            <div className="table-wrap">
              <table className={settings.compactTables ? 'compact' : ''}>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Team</th>
                    <th>Type</th>
                    <th>Leader / Contact</th>
                    <th>Members</th>
                    <th>Coordinates</th>
                    <th>Status</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredTeams.map((team) => (
                    <tr key={team.id}>
                      <td><strong>#{team.id}</strong></td>
                      <td>{team.name}</td>
                      <td>{team.team_type}</td>
                      <td>
                        {team.team_leader || '—'}
                        {team.contact_number ? ` (${team.contact_number})` : ''}
                      </td>
                      <td>{team.member_count}</td>
                      <td>{team.latitude.toFixed(4)}, {team.longitude.toFixed(4)}</td>
                      <td>
                        <span className={statusBadgeClass(team.status)}>{team.status}</span>
                        <div style={{ fontSize: '0.7rem', color: '#94a3b8', marginTop: '0.15rem' }}>
                          {new Date(team.updated_at).toLocaleTimeString()}
                        </div>
                      </td>
                      <td>
                        <div style={{ display: 'flex', gap: '0.35rem', flexWrap: 'wrap' }}>
                          <button
                            type="button"
                            className="btn btn-ghost btn-sm"
                            onClick={() => handleShareGps(team.id)}
                            title="Update coordinates via browser GPS (session only)"
                          >
                            <LocateFixed size={14} />
                          </button>
                          <button
                            type="button"
                            className="btn btn-ghost btn-sm"
                            onClick={() => startEdit(team)}
                            title="Edit team"
                          >
                            <Edit2 size={14} />
                          </button>
                          <button
                            type="button"
                            className="btn btn-ghost btn-sm"
                            onClick={() =>
                              onUpdateTeam(team.id, {
                                status: team.status === 'Available' ? 'Busy' : 'Available',
                              })
                            }
                          >
                            {team.status === 'Available' ? 'Set Busy' : 'Set Available'}
                          </button>
                          <button
                            type="button"
                            className="btn btn-danger btn-sm"
                            onClick={() => onDeleteTeam(team.id)}
                            aria-label={`Delete team ${team.id}`}
                          >
                            <Trash2 size={14} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </>
  )
}
