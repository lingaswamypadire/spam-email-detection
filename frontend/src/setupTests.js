import '@testing-library/jest-dom';

// ResizeObserver mock for Recharts inside jsdom tests
if (typeof window !== 'undefined' && !window.ResizeObserver) {
  window.ResizeObserver = class ResizeObserver {
    observe() {}
    unobserve() {}
    disconnect() {}
  };
}
