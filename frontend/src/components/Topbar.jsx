import { useEffect, useRef, useState } from 'react'
import { Bell, Clock, Menu, Moon, Radio, Satellite, Search, Sun } from 'lucide-react'

export default function Topbar({
  pageTitle,
  pageGroup = 'COMMAND',
  backendHealth,
  notifications,
  onToggleSidebar,
  onNavigate,
  theme = 'dark',
  onToggleTheme,
}) {
  const [now, setNow] = useState(() => new Date())
  const [showNotifs, setShowNotifs] = useState(false)
  const [quickQuery, setQuickQuery] = useState('')
  const popoverRef = useRef(null)

  useEffect(() => {
    const timer = setInterval(() => setNow(new Date()), 1000)
    return () => clearInterval(timer)
  }, [])

  useEffect(() => {
    if (!showNotifs) return undefined
    const handleOutside = (e) => {
      if (popoverRef.current && !popoverRef.current.contains(e.target)) {
        setShowNotifs(false)
      }
    }
    const handleEsc = (e) => {
      if (e.key === 'Escape') setShowNotifs(false)
    }
    document.addEventListener('mousedown', handleOutside)
    document.addEventListener('touchstart', handleOutside)
    document.addEventListener('keydown', handleEsc)
    return () => {
      document.removeEventListener('mousedown', handleOutside)
      document.removeEventListener('touchstart', handleOutside)
      document.removeEventListener('keydown', handleEsc)
    }
  }, [showNotifs])

  const handleSearchKey = (e) => {
    if (e.key !== 'Enter' || !onNavigate) return
    const q = quickQuery.trim().toLowerCase()
    if (!q) return
    if (q.includes('map')) onNavigate('map')
    else if (q.includes('route') || q.includes('plan')) onNavigate('planner')
    else if (q.includes('team')) onNavigate('teams')
    else if (q.includes('vic')) onNavigate('victims')
    else if (q.includes('haz')) onNavigate('hazards')
    else if (q.includes('mis')) onNavigate('missions')
    else if (q.includes('intel') || q.includes('sat') || q.includes('dis')) onNavigate('intel')
    else if (q.includes('ana')) onNavigate('analytics')
    else if (q.includes('set')) onNavigate('settings')
    else if (q.includes('over')) onNavigate('overview')
    setQuickQuery('')
  }

  const formattedTime = now.toLocaleString(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  })

  const isOnline = backendHealth.status === 'online'

  return (
    <header className="topbar">
      <div className="topbar-left">
        <button
          type="button"
          className="menu-toggle"
          onClick={onToggleSidebar}
          aria-label="Toggle navigation menu"
        >
          <Menu size={18} />
        </button>
        <div className="topbar-title-group">
          <div className="topbar-breadcrumb">
            ORBIT RESCUE / {pageGroup} / {pageTitle}
          </div>
          <h1>{pageTitle}</h1>
        </div>
      </div>

      <div className="topbar-search" role="search">
        <Search size={14} />
        <input
          type="search"
          placeholder="Jump to module (e.g. map, route, intel)..."
          aria-label="Jump to module"
          value={quickQuery}
          onChange={(e) => setQuickQuery(e.target.value)}
          onKeyDown={handleSearchKey}
        />
      </div>

      <div className="topbar-right">
        <div className="topbar-clock" title="Local workstation time">
          <Clock size={13} />
          <span>{formattedTime}</span>
        </div>

        <div className="status-pill tactical" title="Satellite Intelligence Decision-Support Mode">
          <Satellite size={12} />
          <span>SAT-SIM</span>
        </div>

        <div
          className={`status-pill ${isOnline ? 'online' : 'offline'}`}
          title={backendHealth.message}
        >
          <Radio size={12} />
          <span>{isOnline ? 'API ONLINE' : 'API OFFLINE'}</span>
        </div>

        {onToggleTheme && (
          <button
            type="button"
            className="icon-btn"
            aria-label={theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}
            title={theme === 'dark' ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
            onClick={onToggleTheme}
          >
            {theme === 'dark' ? <Sun size={16} /> : <Moon size={16} />}
          </button>
        )}

        <div className="popover-anchor" ref={popoverRef}>
          <button
            type="button"
            className="icon-btn"
            aria-label="View notifications"
            aria-expanded={showNotifs}
            onClick={() => setShowNotifs((prev) => !prev)}
          >
            <Bell size={16} />
            {notifications.length > 0 && <span className="notif-dot" />}
          </button>

          {showNotifs && (
            <div className="popover-menu" role="dialog" aria-label="Operational Notices">
              <h3>Operational Notices</h3>
              <div className="notif-list">
                {notifications.map((item, idx) => (
                  <div key={idx} className="notif-item">
                    {item}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        <div className="profile-chip" title="Satellite Intelligence Operator">
          <span className="profile-avatar">OP</span>
          <span>CMD-01</span>
        </div>
      </div>
    </header>
  )
}
