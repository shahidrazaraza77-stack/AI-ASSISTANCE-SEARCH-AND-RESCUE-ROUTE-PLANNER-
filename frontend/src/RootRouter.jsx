import { Suspense, lazy, useEffect, useState } from 'react'
import { LoadingState } from './components/TacticalUI.jsx'

const LandingPage = lazy(() => import('./landing/LandingPage.jsx'))
const App = lazy(() => import('./App.jsx'))

function isDashboardPath(pathname) {
  return pathname === '/dashboard' || pathname.startsWith('/dashboard/')
}

export default function RootRouter() {
  const [pathname, setPathname] = useState(() => window.location.pathname)
  const [theme, setTheme] = useState(() => {
    try {
      return window.localStorage.getItem('orbit_rescue_theme') || 'dark'
    } catch {
      return 'dark'
    }
  })

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme)
    try {
      window.localStorage.setItem('orbit_rescue_theme', theme)
    } catch {
      // ignore storage errors
    }
  }, [theme])

  const toggleTheme = () => setTheme((prev) => (prev === 'dark' ? 'light' : 'dark'))

  useEffect(() => {
    const onPopState = () => setPathname(window.location.pathname)
    window.addEventListener('popstate', onPopState)
    return () => window.removeEventListener('popstate', onPopState)
  }, [])

  const navigateTo = (nextPath) => {
    if (window.location.pathname !== nextPath) {
      window.history.pushState({}, '', nextPath)
      setPathname(nextPath)
      window.scrollTo({ top: 0 })
    }
  }

  return (
    <Suspense
      fallback={
        <div style={{ minHeight: '100vh', display: 'grid', placeItems: 'center', background: '#03060f' }}>
          <LoadingState message="Initializing ORBIT RESCUE..." />
        </div>
      }
    >
      {isDashboardPath(pathname) ? (
        <App theme={theme} onSetTheme={setTheme} onToggleTheme={toggleTheme} />
      ) : (
        <LandingPage onEnterDashboard={() => navigateTo('/dashboard')} />
      )}
    </Suspense>
  )
}
