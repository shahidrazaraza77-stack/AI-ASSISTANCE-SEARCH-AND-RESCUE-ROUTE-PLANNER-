import {
  Activity,
  AlertTriangle,
  BarChart3,
  ChevronLeft,
  ChevronRight,
  ClipboardList,
  LayoutDashboard,
  Map,
  Navigation,
  Orbit,
  Radio,
  Settings,
  Shield,
  Users,
} from 'lucide-react'

export const NAV_ITEMS = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard, group: 'COMMAND' },
  { id: 'map', label: 'Live Rescue Map', icon: Map, group: 'COMMAND' },
  { id: 'planner', label: 'Route Planner', icon: Navigation, group: 'OPERATIONS' },
  { id: 'teams', label: 'Rescue Teams', icon: Shield, group: 'OPERATIONS' },
  { id: 'victims', label: 'Victims', icon: Users, group: 'OPERATIONS' },
  { id: 'missions', label: 'Missions', icon: ClipboardList, group: 'OPERATIONS' },
  { id: 'hazards', label: 'Hazard Zones', icon: AlertTriangle, group: 'INTELLIGENCE' },
  { id: 'intel', label: 'Disaster Intel', icon: Radio, group: 'INTELLIGENCE' },
  { id: 'analytics', label: 'Analytics', icon: BarChart3, group: 'INTELLIGENCE' },
  { id: 'settings', label: 'Settings', icon: Settings, group: 'SYSTEM' },
]

const NAV_GROUPS = ['COMMAND', 'OPERATIONS', 'INTELLIGENCE', 'SYSTEM']

export default function Sidebar({
  activePage,
  onNavigate,
  isOpen,
  onClose,
  collapsed = false,
  onToggleCollapse,
  backendOnline = true,
}) {
  return (
    <>
      <div
        className={`sidebar-backdrop ${isOpen ? 'open' : ''}`}
        onClick={onClose}
        aria-hidden="true"
      />
      <aside className={`sidebar ${isOpen ? 'open' : ''}`} aria-label="Primary Navigation">
        <div className="sidebar-brand">
          <div className="sidebar-brand-left">
            <div className="brand-icon">
              <Orbit size={18} />
            </div>
            <div className="brand-text">
              <div className="brand-title">ORBIT RESCUE</div>
              <div className="brand-subtitle">SAT-INTEL &amp; SAR</div>
            </div>
          </div>
          {onToggleCollapse && (
            <button
              type="button"
              className="collapse-btn"
              onClick={onToggleCollapse}
              aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
              title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            >
              {collapsed ? <ChevronRight size={14} /> : <ChevronLeft size={14} />}
            </button>
          )}
        </div>

        <div className="sidebar-op-bar">
          <span>ORBITAL LINK</span>
          <span style={{ color: backendOnline ? 'var(--accent-green)' : 'var(--accent-orange)' }}>
            {backendOnline ? 'CONNECTED' : 'OFFLINE'}
          </span>
        </div>

        <nav className="sidebar-nav">
          {NAV_GROUPS.map((group) => (
            <div key={group}>
              <div className="nav-section-label">{group}</div>
              {NAV_ITEMS.filter((item) => item.group === group).map((item) => {
                const Icon = item.icon
                const isActive = activePage === item.id
                return (
                  <button
                    key={item.id}
                    type="button"
                    className={`nav-item ${isActive ? 'active' : ''}`}
                    onClick={() => {
                      onNavigate(item.id)
                      onClose()
                    }}
                    aria-current={isActive ? 'page' : undefined}
                    title={collapsed ? item.label : undefined}
                  >
                    <Icon size={17} />
                    <span>{item.label}</span>
                  </button>
                )
              })}
            </div>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
            <Activity size={13} />
            <span>ORBIT RESCUE • 3D GIS</span>
          </div>
        </div>
      </aside>
    </>
  )
}
