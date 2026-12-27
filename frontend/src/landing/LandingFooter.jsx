import { ArrowRight, ArrowUp } from 'lucide-react'

export default function LandingFooter({ onEnterDashboard }) {
  const scrollToTop = () => {
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  return (
    <>
      <section className="landing-final-cta">
        <div className="orbit-container">
          <div className="landing-section-label">COMMAND ENTRY</div>
          <h2 className="landing-section-title">
            THE MISSION STARTS WITH INTELLIGENCE.
          </h2>
          <p className="landing-lead" style={{ margin: '0 auto 1.85rem' }}>
            Explore the geospatial platform built to turn geographic data into
            actionable rescue decisions.
          </p>

          <div style={{ display: 'flex', justifyContent: 'center', gap: '0.85rem', flexWrap: 'wrap' }}>
            <button
              type="button"
              className="btn btn-primary"
              onClick={onEnterDashboard}
            >
              ENTER ORBIT RESCUE
              <ArrowRight size={15} />
            </button>
            <button
              type="button"
              className="btn btn-ghost"
              onClick={scrollToTop}
            >
              <ArrowUp size={15} />
              BACK TO TOP
            </button>
          </div>
        </div>
      </section>

      <footer className="landing-footer">
        <div
          className="orbit-container"
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            flexWrap: 'wrap',
            gap: '0.75rem',
          }}
        >
          <span>ORBIT RESCUE — AI-Assisted Search &amp; Rescue Route Planner</span>
          <span>
            Decision-support &amp; educational simulation only; not for unverified emergency dispatch.
          </span>
        </div>
      </footer>
    </>
  )
}
