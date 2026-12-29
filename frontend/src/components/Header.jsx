import { Menu } from 'lucide-react';
import { ThemeToggle } from './ThemeToggle';

const PAGE_TITLES = {
  dashboard: {
    title: 'Security Overview',
    subtitle: 'Live email classification metrics and recent threat activity',
  },
  analyzer: {
    title: 'Email Analyzer',
    subtitle: 'Inspect an email subject and body with TF-IDF + ML inference',
  },
  performance: {
    title: 'Model Performance',
    subtitle: 'Leakage-free benchmark across 4 ML classifiers on held-out test emails',
  },
  history: {
    title: 'Email History',
    subtitle: 'Privacy-conscious audit log of previously analyzed emails',
  },
  about: {
    title: 'About SpamShield AI',
    subtitle: 'System architecture, NLP pipeline, dataset provenance, and privacy notes',
  },
};

export function Header({ activePage, scheme, onSchemeChange, onOpenMenu }) {
  const meta = PAGE_TITLES[activePage] || PAGE_TITLES.dashboard;

  return (
    <header className="top-header">
      <div className="header-left">
        <button
          type="button"
          className="mobile-menu-btn"
          onClick={onOpenMenu}
          aria-label="Open navigation menu"
        >
          <Menu size={20} aria-hidden="true" />
        </button>
        <div>
          <h1 className="header-title">{meta.title}</h1>
          <p className="header-subtitle">{meta.subtitle}</p>
        </div>
      </div>
      <div className="header-actions">
        <ThemeToggle scheme={scheme} onChange={onSchemeChange} />
      </div>
    </header>
  );
}
