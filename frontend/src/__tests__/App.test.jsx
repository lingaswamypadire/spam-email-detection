import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import App from '../App';

const MOCK_HEALTH = {
  status: 'healthy',
  model_loaded: true,
  model_name: 'Support Vector Machine',
  database_connected: true,
  version: '1.0.0',
};

const MOCK_ANALYTICS = {
  total_analyzed: 2,
  spam_count: 1,
  ham_count: 1,
  spam_percentage: 50.0,
  ham_percentage: 50.0,
  average_confidence: 97.5,
  distribution: [
    { name: 'Ham', count: 1, percentage: 50.0 },
    { name: 'Spam', count: 1, percentage: 50.0 },
  ],
  recent_activity: [
    {
      id: 2,
      subject: 'URGENT PRIZE',
      body_preview: 'Claim your reward now!',
      prediction: 'Spam',
      confidence: 98.2,
      spam_probability: 0.982,
      ham_probability: 0.018,
      model_name: 'Support Vector Machine',
      timestamp: '2026-12-02T12:00:00Z',
    },
  ],
};

const MOCK_METRICS = {
  best_model: 'Support Vector Machine',
  selection_criteria: 'Primary: F1-Score & ROC-AUC',
  models: [
    {
      model_name: 'Support Vector Machine',
      accuracy: 0.986,
      precision: 0.9664,
      recall: 0.9863,
      f1_score: 0.9763,
      roc_auc: 0.9982,
      cv_f1_mean: 0.9808,
      cv_f1_std: 0.0052,
      confusion_matrix: { matrix: [[697, 10], [4, 288]], tn: 697, fp: 10, fn: 4, tp: 288 },
      roc_curve: [
        { fpr: 0.0, tpr: 0.0 },
        { fpr: 1.0, tpr: 1.0 },
      ],
    },
    {
      model_name: 'Logistic Regression',
      accuracy: 0.981,
      precision: 0.9596,
      recall: 0.976,
      f1_score: 0.9677,
      roc_auc: 0.9969,
      cv_f1_mean: 0.9726,
      cv_f1_std: 0.0078,
      confusion_matrix: { matrix: [[695, 12], [7, 285]], tn: 695, fp: 12, fn: 7, tp: 285 },
      roc_curve: [
        { fpr: 0.0, tpr: 0.0 },
        { fpr: 1.0, tpr: 1.0 },
      ],
    },
  ],
  dataset_summary: {
    dataset_name: 'Enron-Spam Email Dataset',
    cleaning: {
      raw_rows: 5171,
      clean_rows: 4992,
      ham_count: 3531,
      spam_count: 1461,
      ham_percentage: 70.73,
      spam_percentage: 29.27,
      empty_rows_removed: 16,
      duplicates_removed: 163,
    },
    split: { random_seed: 42, train_rows: 3993, test_rows: 999 },
  },
  model_metadata: {
    best_model: 'Support Vector Machine',
    test_samples: 999,
  },
};

function createMockFetch() {
  let historyItems = [...MOCK_ANALYTICS.recent_activity];
  return (url, options) => {
    if (url.includes('/api/health')) {
      return Promise.resolve({
        ok: true,
        headers: { get: () => 'application/json' },
        json: async () => MOCK_HEALTH,
      });
    }
    if (url.includes('/api/analytics')) {
      return Promise.resolve({
        ok: true,
        headers: { get: () => 'application/json' },
        json: async () => MOCK_ANALYTICS,
      });
    }
    if (url.includes('/api/models/metrics')) {
      return Promise.resolve({
        ok: true,
        headers: { get: () => 'application/json' },
        json: async () => MOCK_METRICS,
      });
    }
    if (url.includes('/api/predict') && options?.method === 'POST') {
      return Promise.resolve({
        ok: true,
        headers: { get: () => 'application/json' },
        json: async () => ({
          id: 3,
          prediction: 'Spam',
          is_spam: true,
          confidence: 99.1,
          spam_probability: 0.991,
          ham_probability: 0.009,
          model_name: 'Support Vector Machine',
          subject: 'Free Offer',
          body_preview: 'Win cash prize today',
          timestamp: '2026-12-02T12:05:00Z',
        }),
      });
    }
    if (url.includes('/api/history/clear')) {
      const deletedCount = historyItems.length;
      historyItems = [];
      return Promise.resolve({
        ok: true,
        headers: { get: () => 'application/json' },
        json: async () => ({ status: 'cleared', deleted_count: deletedCount }),
      });
    }
    if (url.includes('/api/history')) {
      return Promise.resolve({
        ok: true,
        headers: { get: () => 'application/json' },
        json: async () => ({ total: historyItems.length, items: historyItems }),
      });
    }
    return Promise.reject(new Error(`Unhandled fetch URL: ${url}`));
  };
}

describe('SpamShield AI Frontend', () => {
  beforeEach(() => {
    localStorage.clear();
    document.head.innerHTML = '<meta name="color-scheme" content="light dark" />';
    vi.stubGlobal('fetch', vi.fn(createMockFetch()));
  });

  it('renders dashboard, validates analyzer, switches confusion matrix, and clears history', async () => {
    const user = userEvent.setup();
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('Total Emails Analyzed')).toBeInTheDocument();
      expect(screen.getByText('50.0%')).toBeInTheDocument();
    });

    // Theme toggle switches color-scheme meta & localStorage
    await user.click(screen.getByRole('button', { name: /Dark/i }));
    expect(document.querySelector('meta[name="color-scheme"]').content).toBe('dark');
    expect(localStorage.getItem('color-scheme')).toBe('dark');

    // Analyzer flow
    await user.click(screen.getByRole('button', { name: /Email Analyzer/i }));
    await user.click(screen.getByRole('button', { name: /Analyze Email/i }));
    expect(screen.getByRole('alert')).toHaveTextContent(/enter the email body/i);

    await user.type(screen.getByLabelText(/Email Subject/i), 'Free Offer');
    await user.type(screen.getByLabelText(/Email Body/i), 'Win cash prize today');
    await user.click(screen.getByRole('button', { name: /Analyze Email/i }));

    await waitFor(() => {
      expect(screen.getByText('SPAM DETECTED')).toBeInTheDocument();
      expect(screen.getByText('99.10% Confidence')).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /Clear Input/i }));
    expect(screen.getByRole('textbox', { name: /Email Body/i })).toHaveValue('');

    // Model Performance confusion matrix switching
    await user.click(screen.getByRole('button', { name: /Model Performance/i }));
    await waitFor(() => {
      expect(screen.getByText('697')).toBeInTheDocument();
    });
    await user.click(screen.getByRole('button', { name: 'Logistic Regression' }));
    expect(screen.getByText('695')).toBeInTheDocument();

    // History search, filter, and clear confirmation
    await user.click(screen.getByRole('button', { name: /Email History/i }));
    await waitFor(() => {
      expect(screen.getByText('URGENT PRIZE')).toBeInTheDocument();
    });

    await user.selectOptions(screen.getByLabelText(/Classification Filter/i), 'spam');
    await user.click(screen.getByRole('button', { name: /Clear History/i }));
    await user.click(screen.getByRole('button', { name: /Confirm Clear All/i }));

    await waitFor(() => {
      expect(screen.getByText(/No matching email analysis records found/i)).toBeInTheDocument();
    });

    // About page
    await user.click(screen.getByRole('button', { name: /About Project/i }));
    expect(screen.getByText(/Privacy & Data Retention Limitations/i)).toBeInTheDocument();
  });
});
