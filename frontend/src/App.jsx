import React, { useState, Component } from 'react'
import Dashboard from './components/Dashboard'
import NewDispute from './components/NewDispute'
import CaseDetail from './components/CaseDetail'

class ErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false, error: null }
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error }
  }

  componentDidCatch(error, errorInfo) {
    console.error('UI Error caught by boundary:', error, errorInfo)
  }

  render() {
    if (this.state.hasError) {
      return (
        <div style={{ padding: 40, fontFamily: 'sans-serif' }}>
          <h2 style={{ color: '#e53e3e' }}>Something went wrong in the UI</h2>
          <pre style={{ background: '#f7fafc', padding: 16, borderRadius: 8, overflow: 'auto' }}>
            {this.state.error?.toString()}
          </pre>
          <button
            style={{ padding: '8px 16px', background: '#3182ce', color: '#fff', border: 'none', borderRadius: 4, cursor: 'pointer' }}
            onClick={() => window.location.reload()}
          >
            Reload page
          </button>
        </div>
      )
    }
    return this.props.children
  }
}

export default function App() {
  const [view, setView] = useState({ name: 'dashboard' })

  return (
    <ErrorBoundary>
      <div className="app-shell">
        <aside className="sidebar">
          <div>
            <div className="brand">Docket<span className="dot">.</span></div>
            <div className="brand-tag">Evidence-weighed dispute resolution, in minutes.</div>
          </div>
          <nav>
            <button
              className={`nav-btn ${view.name === 'dashboard' ? 'active' : ''}`}
              onClick={() => setView({ name: 'dashboard' })}
            >
              All disputes
            </button>
            <button
              className={`nav-btn ${view.name === 'new' ? 'active' : ''}`}
              onClick={() => setView({ name: 'new' })}
            >
              File a dispute
            </button>
          </nav>
          <div className="sidebar-footer">
            Frictionless Dispute &amp; Chargeback Resolution — prototype
          </div>
        </aside>

        {view.name === 'dashboard' && (
          <Dashboard
            onOpenCase={(id) => setView({ name: 'detail', id })}
            onNewCase={() => setView({ name: 'new' })}
          />
        )}
        {view.name === 'new' && (
          <NewDispute
            onCreated={(id) => setView({ name: 'detail', id })}
            onCancel={() => setView({ name: 'dashboard' })}
          />
        )}
        {view.name === 'detail' && (
          <CaseDetail caseId={view.id} onBack={() => setView({ name: 'dashboard' })} />
        )}
      </div>
    </ErrorBoundary>
  )
}

