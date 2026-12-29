import { Monitor, Moon, Sun } from 'lucide-react';

export function ThemeToggle({ scheme, onChange }) {
  const options = [
    { id: 'system', label: 'System', icon: Monitor },
    { id: 'light', label: 'Light', icon: Sun },
    { id: 'dark', label: 'Dark', icon: Moon },
  ];

  return (
    <div className="theme-switcher" role="group" aria-label="Color theme">
      {options.map(({ id, label, icon: Icon }) => (
        <button
          key={id}
          type="button"
          className="theme-btn"
          aria-pressed={scheme === id}
          onClick={() => onChange(id)}
          title={`Use ${label.toLowerCase()} theme`}
        >
          <Icon size={14} aria-hidden="true" />
          <span>{label}</span>
        </button>
      ))}
    </div>
  );
}
