import { useEffect, useState } from 'react';

const STORAGE_KEY = 'color-scheme';

function getInitialScheme() {
  try {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (stored === 'light' || stored === 'dark') {
      return stored;
    }
  } catch {
    // Ignore restricted storage errors
  }
  return 'system';
}

function applyMetaColorScheme(scheme) {
  const meta = document.querySelector('meta[name="color-scheme"]');
  if (meta) {
    meta.content = scheme === 'system' ? 'light dark' : scheme;
  }
}

export function useTheme() {
  const [scheme, setScheme] = useState(getInitialScheme);

  useEffect(() => {
    applyMetaColorScheme(scheme);
    try {
      if (scheme === 'system') {
        localStorage.removeItem(STORAGE_KEY);
      } else {
        localStorage.setItem(STORAGE_KEY, scheme);
      }
    } catch {
      // Ignore storage persistence errors
    }
  }, [scheme]);

  useEffect(() => {
    const onStorage = (event) => {
      if (event.key === STORAGE_KEY) {
        const next = event.newValue === 'light' || event.newValue === 'dark' ? event.newValue : 'system';
        setScheme(next);
      }
    };
    window.addEventListener('storage', onStorage);
    return () => window.removeEventListener('storage', onStorage);
  }, []);

  return { scheme, setScheme };
}
