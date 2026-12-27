import { useEffect, useState } from 'react'
import { ArrowRight, Box, Home, Menu, Orbit, Settings, Target, X } from 'lucide-react'

const LINKS = [
  { id: 'hero', label: 'Overview', icon: Home },
  { id: 'mission', label: 'Mission', icon: Target },
  { id: 'capabilities', label: 'Capabilities', icon: Box },
  { id: 'technology', label: 'Technology', icon: Settings },
]

export default function LandingNavbar({ onEnterDashboard }) {
  const [scrolled, setScrolled] = useState(false)
  const [activeId, setActiveId] = useState('hero')
  const [mobileOpen, setMobileOpen] = useState(false)

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 24)
    window.addEventListener('scroll', onScroll, { passive: true })
    return () => window.removeEventListener('scroll', onScroll)
  }, [])

  const scrollTo = (id) => {
    setActiveId(id)
    setMobileOpen(false)
    const el = document.getElementById(id)
    if (el) {
      el.scrollIntoView({ behavior: 'smooth' })
    }
  }

  return (
    <>
      <nav className={`landing-nav ${scrolled ? 'scrolled' : ''}`} aria-label="Landing Navigation">
        <div className="landing-nav-inner">
          <a
            href="#hero"
            className="landing-brand"
            onClick={(e) => {
              e.preventDefault()
              scrollTo('hero')
            }}
          >
            <div className="landing-brand-mark">
              <Orbit size={20} />
            </div>
            <div>
              <div className="landing-brand-title">
                ORBIT <span style={{ color: '#22d3ee' }}>RESCUE</span>
              </div>
              <div className="landing-brand-sub">
                SATELLITE INTELLIGENCE &amp; DISASTER RESPONSE SYSTEM
              </div>
            </div>
          </a>

          <div className="landing-links-pill">
            {LINKS.map((link) => {
              const Icon = link.icon
              return (
                <button
                  key={link.id}
                  type="button"
                  className={`landing-link ${activeId === link.id ? 'active' : ''}`}
                  onClick={() => scrollTo(link.id)}
                >
                  <Icon size={14} color={activeId === link.id ? '#22d3ee' : '#94a3b8'} />
                  <span>{link.label}</span>
                </button>
              )
            })}
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
            <button
              type="button"
              className="btn btn-primary btn-sm landing-nav-cta landing-cta-glow"
              onClick={onEnterDashboard}
            >
              ENTER DASHBOARD
              <ArrowRight size={14} />
            </button>
            <button
              type="button"
              className="landing-mobile-toggle"
              aria-label="Toggle landing menu"
              aria-expanded={mobileOpen}
              onClick={() => setMobileOpen((prev) => !prev)}
            >
              {mobileOpen ? <X size={18} /> : <Menu size={18} />}
            </button>
          </div>
        </div>
      </nav>

      {mobileOpen && (
        <div className="landing-mobile-drawer" role="dialog" aria-label="Mobile Navigation">
          {LINKS.map((link) => (
            <button
              key={link.id}
              type="button"
              className={`landing-link ${activeId === link.id ? 'active' : ''}`}
              style={{ justifyContent: 'flex-start' }}
              onClick={() => scrollTo(link.id)}
            >
              {link.label}
            </button>
          ))}
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => {
              setMobileOpen(false)
              onEnterDashboard()
            }}
          >
            ENTER DASHBOARD
            <ArrowRight size={15} />
          </button>
        </div>
      )}
    </>
  )
}
