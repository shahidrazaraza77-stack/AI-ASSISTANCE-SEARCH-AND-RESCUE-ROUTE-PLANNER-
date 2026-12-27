import { useState } from 'react'
import '../styles/landing.css'
import CapabilitiesSection from './CapabilitiesSection.jsx'
import HeroSection from './HeroSection.jsx'
import LandingFooter from './LandingFooter.jsx'
import LandingNavbar from './LandingNavbar.jsx'
import MissionSection from './MissionSection.jsx'
import TechnologySection from './TechnologySection.jsx'

export default function LandingPage({ onEnterDashboard }) {
  const [isTransitioning, setIsTransitioning] = useState(false)

  const handleEnter = () => {
    if (isTransitioning) return
    const prefersReduced =
      typeof window !== 'undefined' &&
      window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
    if (prefersReduced) {
      onEnterDashboard()
      return
    }
    setIsTransitioning(true)
    setTimeout(() => {
      onEnterDashboard()
    }, 380)
  }

  return (
    <div className={`orbit-landing ${isTransitioning ? 'is-transitioning' : ''}`}>
      <LandingNavbar onEnterDashboard={handleEnter} />
      <main>
        <HeroSection onEnterDashboard={handleEnter} isTransitioning={isTransitioning} />
        <MissionSection />
        <CapabilitiesSection />
        <TechnologySection />
      </main>
      <LandingFooter onEnterDashboard={handleEnter} />
    </div>
  )
}
