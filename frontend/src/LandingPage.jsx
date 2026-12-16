import { useState } from 'react';
import './LandingPage.css';

function LandingPage({
  isAuthenticated = false,
  onLoginClick,
  onRegisterClick,
  onDashboardClick,
}) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const scrollToSection = (sectionId) => {
    setMobileMenuOpen(false);
    const el = document.getElementById(sectionId);
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  };

  const whyProblems = [
    'Household asset details, receipts, and serial notes often end up scattered.',
    'Preventive maintenance dates and servicing schedules are easy to forget.',
    'Appliance and gadget warranty expiry dates can be missed when needed most.',
    'Shared household expenses can be difficult to track clearly across members.',
    'Family members lack one shared view of household items and responsibilities.',
  ];

  const features = [
    {
      title: 'Family Asset Management',
      description: 'Organize household assets and track personal or shared family ownership.',
      icon: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z" />
          <polyline points="3.27 6.96 12 12.01 20.73 6.96" />
          <line x1="12" y1="22.08" x2="12" y2="12" />
        </svg>
      ),
    },
    {
      title: 'Maintenance Management',
      description: 'Record maintenance tasks, status progress, due dates and service costs.',
      icon: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z" />
        </svg>
      ),
    },
    {
      title: 'Household Expense Tracking',
      description: 'Track and organize family expenses by category, date, and payer.',
      icon: (
        <span style={{ fontSize: '18px', fontWeight: '800' }}>₹</span>
      ),
    },
    {
      title: 'Warranty Tracking',
      description: 'Keep track of warranty expiry dates across active, expiring, and expired items.',
      icon: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
          <polyline points="9 12 11 14 15 10" />
        </svg>
      ),
    },
    {
      title: 'Smart Notifications',
      description: 'Receive timely reminders for upcoming maintenance deadlines and expiring warranties.',
      icon: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" />
          <path d="M13.73 21a2 2 0 0 1-3.46 0" />
        </svg>
      ),
    },
    {
      title: 'AI Home Insights',
      description: 'Surface rule-based household insights for overdue tasks, upcoming maintenance, expiring warranties, and spending totals.',
      icon: (
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M12 2v4" />
          <path d="M12 18v4" />
          <path d="M4.93 4.93l2.83 2.83" />
          <path d="M16.24 16.24l2.83 2.83" />
          <path d="M2 12h4" />
          <path d="M18 12h4" />
          <path d="M4.93 19.07l2.83-2.83" />
          <path d="M16.24 7.76l2.83-2.83" />
        </svg>
      ),
    },
  ];

  const steps = [
    {
      number: '1',
      title: 'Create an Account',
      description: 'Register for HomeMemory with your name, email, and family role.',
    },
    {
      number: '2',
      title: 'Create or Join a Family',
      description: 'Set up a new family space or join an existing household via an invite code.',
    },
    {
      number: '3',
      title: 'Manage Your Home',
      description: 'Organize assets, maintenance, expenses, warranties, and notifications in one place.',
    },
  ];

  return (
    <div className="hm-landing-root">
      {/* NAVIGATION HEADER */}
      <header className="hm-landing-header">
        <div className="hm-landing-container hm-landing-nav-inner">
          <button
            type="button"
            className="hm-landing-brand"
            onClick={() => scrollToSection('home')}
          >
            <span className="hm-landing-brand-icon" aria-hidden="true">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />
                <polyline points="9 22 9 12 15 12 15 22" />
              </svg>
            </span>
            <span className="hm-landing-brand-text">
              Home<span>Memory</span>
            </span>
          </button>

          <nav className="hm-landing-nav-links" aria-label="Welcome page navigation">
            <button type="button" className="hm-landing-nav-link" onClick={() => scrollToSection('home')}>
              Home
            </button>
            <button type="button" className="hm-landing-nav-link" onClick={() => scrollToSection('features')}>
              Features
            </button>
            <button type="button" className="hm-landing-nav-link" onClick={() => scrollToSection('about')}>
              About
            </button>
          </nav>

          <div className="hm-landing-nav-actions">
            {isAuthenticated && (
              <button type="button" className="hm-landing-btn-dark" onClick={onDashboardClick}>
                Dashboard
              </button>
            )}
            <button type="button" className="hm-landing-btn-ghost" onClick={onLoginClick}>
              Login
            </button>
            <button type="button" className="hm-landing-btn-primary" onClick={onRegisterClick}>
              Sign Up
            </button>
          </div>

          <button
            type="button"
            className="hm-landing-mobile-toggle"
            onClick={() => setMobileMenuOpen((prev) => !prev)}
            aria-label={mobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
            aria-expanded={mobileMenuOpen}
          >
            {mobileMenuOpen ? '✕' : '☰'}
          </button>
        </div>

        <div className={`hm-landing-mobile-menu ${mobileMenuOpen ? 'open' : ''}`}>
          <button type="button" className="hm-landing-nav-link" onClick={() => scrollToSection('home')}>
            Home
          </button>
          <button type="button" className="hm-landing-nav-link" onClick={() => scrollToSection('features')}>
            Features
          </button>
          <button type="button" className="hm-landing-nav-link" onClick={() => scrollToSection('about')}>
            About
          </button>
          <div className="hm-landing-mobile-actions">
            {isAuthenticated ? (
              <button type="button" className="hm-landing-btn-dark" onClick={onDashboardClick}>
                Dashboard
              </button>
            ) : (
              <>
                <button type="button" className="hm-landing-btn-ghost" onClick={onLoginClick}>
                  Login
                </button>
                <button type="button" className="hm-landing-btn-primary" onClick={onRegisterClick}>
                  Sign Up
                </button>
              </>
            )}
          </div>
          {isAuthenticated && (
            <div className="hm-landing-mobile-actions">
              <button type="button" className="hm-landing-btn-ghost" onClick={onLoginClick}>
                Login
              </button>
              <button type="button" className="hm-landing-btn-primary" onClick={onRegisterClick}>
                Sign Up
              </button>
            </div>
          )}
        </div>
      </header>

      {/* HERO SECTION */}
      <section id="home" className="hm-landing-hero">
        <div className="hm-landing-container">
          <div className="hm-landing-eyebrow">Family Home Asset &amp; Maintenance System</div>
          <h1 className="hm-landing-hero-title">Your Family&apos;s Home, All in One Place.</h1>
          <p className="hm-landing-hero-desc">
            Manage household assets, track maintenance, monitor expenses and never miss a warranty reminder. Keep your family&apos;s home organized with HomeMemory.
          </p>
          <div className="hm-landing-hero-cta">
            <button type="button" className="hm-landing-btn-primary" onClick={onRegisterClick}>
              Get Started
            </button>
            <button type="button" className="hm-landing-btn-ghost" onClick={onLoginClick}>
              Login
            </button>
            {isAuthenticated && (
              <button type="button" className="hm-landing-btn-dark" onClick={onDashboardClick}>
                Open Dashboard
              </button>
            )}
          </div>
        </div>
      </section>

      {/* STATIC DASHBOARD PREVIEW */}
      <section className="hm-landing-preview-wrap" aria-label="Sample Dashboard Preview">
        <div className="hm-landing-container">
          <div className="hm-landing-preview-shell">
            <div className="hm-landing-preview-banner">
              <div className="hm-landing-preview-badge">
                <span className="hm-landing-preview-dot" aria-hidden="true" />
                <span>Sample Dashboard Preview</span>
              </div>
              <span className="hm-landing-preview-note">
                Static preview using fictional household sample data
              </span>
            </div>

            <div className="hm-landing-preview-frame">
              <aside className="hm-landing-preview-sidebar" aria-hidden="true">
                <div className="hm-landing-preview-ws">
                  <div className="hm-landing-preview-ws-avatar">S</div>
                  <div>
                    <div className="hm-landing-preview-ws-name">Sample Family</div>
                    <div className="hm-landing-preview-ws-sub">Family space</div>
                  </div>
                </div>
                <div className="hm-landing-preview-nav-item active">Overview</div>
                <div className="hm-landing-preview-nav-item">Family</div>
                <div className="hm-landing-preview-nav-item">My assets</div>
                <div className="hm-landing-preview-nav-item">Maintenance</div>
                <div className="hm-landing-preview-nav-item">Expenses</div>
                <div className="hm-landing-preview-nav-item">Warranties</div>
                <div className="hm-landing-preview-nav-item">
                  <span>Notifications</span>
                  <span className="hm-landing-preview-nav-pill">2</span>
                </div>
              </aside>

              <div className="hm-landing-preview-main">
                <div className="hm-landing-preview-topbar">
                  <div className="hm-landing-preview-greeting">Hello, Sample Member</div>
                  <div className="hm-landing-preview-user-chip">
                    <span className="hm-landing-preview-user-dot">S</span>
                    <span>Sample Household</span>
                  </div>
                </div>

                <div className="hm-landing-preview-grid-top">
                  <div className="hm-landing-preview-card">
                    <div className="hm-landing-preview-card-label">Assets</div>
                    <div className="hm-landing-preview-card-val">
                      <span className="hm-landing-preview-card-num">8</span>
                      <span className="hm-landing-preview-tag hm-landing-tag-green">In Catalog</span>
                    </div>
                    <div className="hm-landing-preview-card-foot">3 shared • 5 personal</div>
                  </div>

                  <div className="hm-landing-preview-card">
                    <div className="hm-landing-preview-card-label">Expenses</div>
                    <div className="hm-landing-preview-card-val">
                      <span className="hm-landing-preview-card-num">₹12,450</span>
                      <span className="hm-landing-preview-tag hm-landing-tag-green">Active</span>
                    </div>
                    <div className="hm-landing-preview-card-foot">4 entries • Total spend</div>
                  </div>

                  <div className="hm-landing-preview-card">
                    <div className="hm-landing-preview-card-label">Tasks</div>
                    <div className="hm-landing-preview-card-val">
                      <span className="hm-landing-preview-card-num">2</span>
                      <span className="hm-landing-preview-tag hm-landing-tag-amber">Pending</span>
                    </div>
                    <div className="hm-landing-preview-card-foot">6 completed • 8 total</div>
                  </div>

                  <div className="hm-landing-preview-card">
                    <div className="hm-landing-preview-card-label">Warranty coverage</div>
                    <div className="hm-landing-preview-card-val">
                      <span className="hm-landing-preview-card-num">5 of 8</span>
                      <span className="hm-landing-preview-tag hm-landing-tag-red">1 Expiring</span>
                    </div>
                    <div className="hm-landing-preview-progress">
                      <div className="hm-landing-preview-progress-fill" />
                    </div>
                    <div className="hm-landing-preview-card-foot">under active warranty</div>
                  </div>
                </div>

                <div className="hm-landing-preview-grid-mid">
                  <div className="hm-landing-preview-card">
                    <div className="hm-landing-preview-card-label">Assets by category</div>
                    <div className="hm-landing-preview-bars">
                      <div className="hm-landing-preview-bar-col">
                        <div className="hm-landing-preview-bar" style={{ height: '54px', background: '#0f172a' }} />
                        <span className="hm-landing-preview-bar-lbl">Elec</span>
                      </div>
                      <div className="hm-landing-preview-bar-col">
                        <div className="hm-landing-preview-bar" style={{ height: '42px', background: '#cbd5e1' }} />
                        <span className="hm-landing-preview-bar-lbl">Appli</span>
                      </div>
                      <div className="hm-landing-preview-bar-col">
                        <div className="hm-landing-preview-bar" style={{ height: '28px', background: '#94a3b8' }} />
                        <span className="hm-landing-preview-bar-lbl">Furn</span>
                      </div>
                      <div className="hm-landing-preview-bar-col">
                        <div className="hm-landing-preview-bar" style={{ height: '16px', background: '#64748b' }} />
                        <span className="hm-landing-preview-bar-lbl">Veh</span>
                      </div>
                      <div className="hm-landing-preview-bar-col">
                        <div className="hm-landing-preview-bar" style={{ height: '12px', background: '#00ba88' }} />
                        <span className="hm-landing-preview-bar-lbl">Other</span>
                      </div>
                    </div>
                  </div>

                  <div className="hm-landing-preview-card">
                    <div className="hm-landing-preview-card-label">AI Home Insights</div>
                    <div className="hm-landing-preview-insights">
                      <div className="hm-landing-preview-insight-box">
                        <div className="hm-landing-preview-insight-title">🔧 1 Upcoming Maintenance Task</div>
                        <div className="hm-landing-preview-insight-text">
                          AC Filter Service scheduled for this week.
                        </div>
                      </div>
                      <div className="hm-landing-preview-insight-box">
                        <div className="hm-landing-preview-insight-title">🛡️ 1 Warranty Expiring Soon</div>
                        <div className="hm-landing-preview-insight-text">
                          Smart Refrigerator warranty expires within 30 days.
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* WHY HOMEMEMORY SECTION */}
      <section className="hm-landing-section hm-landing-section-alt">
        <div className="hm-landing-container">
          <div className="hm-landing-section-head">
            <span className="hm-landing-section-kicker">Why HomeMemory?</span>
            <h2 className="hm-landing-section-title">Solve everyday household organization challenges</h2>
            <p className="hm-landing-section-sub">
              Managing a family home involves dozens of appliances, bills, and service dates. HomeMemory brings them together in one shared family system.
            </p>
          </div>

          <div className="hm-landing-why-grid">
            {whyProblems.map((problem, index) => (
              <div className="hm-landing-why-card" key={index}>
                <div className="hm-landing-why-icon" aria-hidden="true">
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round">
                    <polyline points="20 6 9 17 4 12" />
                  </svg>
                </div>
                <p className="hm-landing-why-text">{problem}</p>
              </div>
            ))}
          </div>

          <p className="hm-landing-why-summary">
            HomeMemory brings assets, maintenance schedules, warranties, expenses, and reminders together so every family member stays aligned.
          </p>
        </div>
      </section>

      {/* FEATURES SECTION */}
      <section id="features" className="hm-landing-section">
        <div className="hm-landing-container">
          <div className="hm-landing-section-head">
            <span className="hm-landing-section-kicker">Features</span>
            <h2 className="hm-landing-section-title">Everything your family needs to manage home operations</h2>
            <p className="hm-landing-section-sub">
              Built around family workspaces with personal and shared ownership controls.
            </p>
          </div>

          <div className="hm-landing-features-grid">
            {features.map((feature) => (
              <article className="hm-landing-feature-card" key={feature.title}>
                <div className="hm-landing-feature-icon" aria-hidden="true">
                  {feature.icon}
                </div>
                <h3 className="hm-landing-feature-title">{feature.title}</h3>
                <p className="hm-landing-feature-desc">{feature.description}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* HOW IT WORKS SECTION */}
      <section className="hm-landing-section hm-landing-section-alt">
        <div className="hm-landing-container">
          <div className="hm-landing-section-head">
            <span className="hm-landing-section-kicker">How It Works</span>
            <h2 className="hm-landing-section-title">Get your family organized in three simple steps</h2>
          </div>

          <div className="hm-landing-steps-grid">
            {steps.map((step) => (
              <div className="hm-landing-step-card" key={step.number}>
                <div className="hm-landing-step-num">{step.number}</div>
                <h3 className="hm-landing-step-title">{step.title}</h3>
                <p className="hm-landing-step-desc">{step.description}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ABOUT HOMEMEMORY SECTION */}
      <section id="about" className="hm-landing-section">
        <div className="hm-landing-container">
          <div className="hm-landing-about-card">
            <span className="hm-landing-section-kicker">About HomeMemory</span>
            <h2 className="hm-landing-section-title">Designed for modern households</h2>
            <p className="hm-landing-about-text">
              HomeMemory is a family-based AI home asset and maintenance management system designed to help families organize household assets, manage maintenance activities, track expenses, monitor warranties and stay informed through notifications.
            </p>
            <div className="hm-landing-hero-cta">
              <button type="button" className="hm-landing-btn-primary" onClick={onRegisterClick}>
                Get Started
              </button>
              <button type="button" className="hm-landing-btn-ghost" onClick={onLoginClick}>
                Login
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* FOOTER */}
      <footer className="hm-landing-footer">
        <div className="hm-landing-container hm-landing-footer-inner">
          <div>
            <div className="hm-landing-footer-brand">
              Home<span>Memory</span>
            </div>
            <p className="hm-landing-footer-desc">
              A family-based AI home asset and maintenance management system for organizing your household.
            </p>
          </div>

          <div className="hm-landing-footer-links">
            <button type="button" className="hm-landing-footer-link" onClick={() => scrollToSection('home')}>
              Home
            </button>
            <button type="button" className="hm-landing-footer-link" onClick={() => scrollToSection('features')}>
              Features
            </button>
            <button type="button" className="hm-landing-footer-link" onClick={() => scrollToSection('about')}>
              About
            </button>
            <button type="button" className="hm-landing-footer-link" onClick={onLoginClick}>
              Login
            </button>
            <button type="button" className="hm-landing-footer-link" onClick={onRegisterClick}>
              Sign Up
            </button>
          </div>
        </div>
      </footer>
    </div>
  );
}

export default LandingPage;

