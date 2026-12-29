const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  });

  const contentType = response.headers.get('content-type') || '';
  const data = contentType.includes('application/json') ? await response.json() : null;

  if (!response.ok) {
    const detail = data?.detail;
    const message = Array.isArray(detail)
      ? detail.map((d) => d.msg).join('; ')
      : detail || `Request failed with status ${response.status}`;
    throw new Error(message);
  }
  return data;
}

export const api = {
  getHealth: () => request('/api/health'),
  predictEmail: (payload) =>
    request('/api/predict', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getAnalytics: () => request('/api/analytics'),
  getModelMetrics: () => request('/api/models/metrics'),
  getHistory: ({ search = '', classification = 'all', limit = 100 } = {}) => {
    const params = new URLSearchParams();
    if (search.trim()) params.set('search', search.trim());
    if (classification && classification !== 'all') params.set('classification', classification);
    params.set('limit', String(limit));
    return request(`/api/history?${params.toString()}`);
  },
  clearHistory: () =>
    request('/api/history/clear', {
      method: 'POST',
    }),
};
