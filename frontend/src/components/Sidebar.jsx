import {
  BarChart3,
  History,
  Info,
  LayoutDashboard,
  MailSearch,
  X,
} from 'lucide-react';
import logoUrl from '../assets/logo.svg';

const NAV_ITEMS = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'analyzer', label: 'Email Analyzer', icon: MailSearch },
  { id: 'performance', label: 'Model Performance', icon: BarChart3 },
  { id: 'history', label: 'Email History', icon: History },
  { id: 'about', label: 'About Project', icon: Info },
];

export function Sidebar({ activePage, onNavigate, health, isOpen, onClose }) {
  const isHealthy = health?.status === 'healthy';

  return (
    <>
      <div
        className={`sidebar-backdrop ${isOpen ? 'open' : ''}`}
        onClick={onClose}
        aria-hidden="true"
      />
      <aside className={`sidebar ${isOpen ? 'open' : ''}`} aria-label="Primary navigation">
        <div className="sidebar-brand">
          <img src={logoUrl} alt="SpamShield AI logo" />
          <div>
            <p className="sidebar-brand-title">SpamShield AI</p>
            <p className="sidebar-brand-sub">NLP Threat Detection</p>
          </div>
          {isOpen && (
            <button
              type="button"
              className="mobile-menu-btn"
              style={{ marginInlineStart: 'auto' }}
              onClick={onClose}
              aria-label="Close navigation menu"
            >
              <X size={18} aria-hidden="true" />
            </button>
          )}
        </div>

        <nav aria-label="Dashboard sections">
          <ul className="nav-list">
            {NAV_ITEMS.map(({ id, label, icon: Icon }) => (
              <li key={id}>
                <button
                  type="button"
                  className="nav-btn"
                  aria-current={activePage === id ? 'page' : undefined}
                  onClick={() => {
                    onNavigate(id);
                    onClose();
                  }}
                >
                  <Icon size={18} aria-hidden="true" />
                  <span>{label}</span>
                </button>
              </li>
            ))}
          </ul>
        </nav>

        <div className="sidebar-footer">
          <div className="status-pill" aria-live="polite">
            <span className={`status-dot ${isHealthy ? 'online' : 'offline'}`} aria-hidden="true" />
            <span>{isHealthy ? 'API & Model Online' : 'Checking API Status...'}</span>
          </div>
          {health?.model_name && (
            <span className="form-hint" style={{ paddingInline: '0.25rem' }}>
              Active: {health.model_name}
            </span>
          )}
        </div>
      </aside>
    </>
  );
}
