import { useState } from 'react'
import Sidebar, { NAV_ITEMS } from '../components/Sidebar.jsx'
import Topbar from '../components/Topbar.jsx'

export default function DashboardLayout({
  activePage,
  onNavigate,
  backendHealth,
  notifications,
  showDemoBanner,
  theme = 'dark',
  onToggleTheme,
  children,
}) {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)
  const currentNav = NAV_ITEMS.find((item) => item.id === activePage)
  const pageTitle = currentNav ? currentNav.label : 'Overview'
  const pageGroup = currentNav ? currentNav.group : 'COMMAND'

  return (
    <div className={`app-shell ${sidebarCollapsed ? 'sidebar-collapsed' : ''}`}>
      <Sidebar
        activePage={activePage}
        onNavigate={onNavigate}
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        collapsed={sidebarCollapsed}
        onToggleCollapse={() => setSidebarCollapsed((prev) => !prev)}
        backendOnline={backendHealth?.status === 'online'}
      />

      <div className="main-wrapper">
        <Topbar
          pageTitle={pageTitle}
          pageGroup={pageGroup}
          backendHealth={backendHealth}
          notifications={notifications}
          onToggleSidebar={() => setSidebarOpen((prev) => !prev)}
          onNavigate={onNavigate}
          theme={theme}
          onToggleTheme={onToggleTheme}
        />

        <main className="page-content">
          {showDemoBanner && (
            <div className="demo-banner" role="note">
              <span>
                <strong>ORBIT RESCUE NOTICE:</strong> All telemetry, rescue teams,
                victims, and route records are loaded from SQLite + FastAPI, with
                live Open-Meteo weather observations where configured. 3D Earth
                visualization is a geospatial reference display; not live satellite imagery.
              </span>
            </div>
          )}
          {children}
        </main>
      </div>
    </div>
  )
}
