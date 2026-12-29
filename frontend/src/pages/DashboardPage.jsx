import {
  Activity,
  AlertTriangle,
  ArrowRight,
  MailCheck,
  Percent,
  ShieldAlert,
  ShieldCheck,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { StatCard } from '../components/StatCard';

const COLORS = {
  Ham: '#10b981',
  Spam: '#ef4444',
};

export function DashboardPage({ analytics, loading, onNavigate }) {
  if (loading && !analytics) {
    return (
      <div className="card" role="status" aria-live="polite">
        <div className="btn-row">
          <span className="spinner" aria-hidden="true" />
          <span>Loading live dashboard analytics...</span>
        </div>
      </div>
    );
  }

  const total = analytics?.total_analyzed ?? 0;
  const spamCount = analytics?.spam_count ?? 0;
  const hamCount = analytics?.ham_count ?? 0;
  const spamPct = analytics?.spam_percentage ?? 0;
  const avgConfidence = analytics?.average_confidence ?? 0;
  const distribution = analytics?.distribution ?? [
    { name: 'Ham', count: 0, percentage: 0 },
    { name: 'Spam', count: 0, percentage: 0 },
  ];
  const recent = analytics?.recent_activity ?? [];

  return (
    <div>
      <section className="stats-grid" aria-label="Classification summary statistics">
        <StatCard
          label="Total Emails Analyzed"
          value={total.toLocaleString()}
          helper={total > 0 ? `Avg confidence: ${avgConfidence.toFixed(1)}%` : 'No emails analyzed yet'}
          icon={Activity}
        />
        <StatCard
          label="Spam Emails Detected"
          value={spamCount.toLocaleString()}
          helper="Flagged as malicious or unsolicited"
          icon={ShieldAlert}
          variant="spam"
        />
        <StatCard
          label="Ham Emails Detected"
          value={hamCount.toLocaleString()}
          helper="Verified legitimate messages"
          icon={MailCheck}
          variant="ham"
        />
        <StatCard
          label="Spam Detection Rate"
          value={`${spamPct.toFixed(1)}%`}
          helper="Share of analyzed emails marked Spam"
          icon={Percent}
          variant={spamPct > 50 ? 'spam' : 'default'}
        />
      </section>

      <div className="grid-2">
        <section className="card" aria-labelledby="dist-chart-heading">
          <div className="card-header">
            <div>
              <h2 id="dist-chart-heading" className="card-title">
                Classification Distribution
              </h2>
              <p className="card-subtitle">Ham vs. Spam breakdown from analyzed emails</p>
            </div>
          </div>

          {total === 0 ? (
            <div style={{ paddingBlock: '2.5rem', textAlign: 'center' }}>
              <p className="card-subtitle" style={{ marginBlockEnd: '1rem' }}>
                Analyze at least one email to visualize live classification distribution.
              </p>
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => onNavigate('analyzer')}
              >
                <span>Open Email Analyzer</span>
                <ArrowRight size={16} aria-hidden="true" />
              </button>
            </div>
          ) : (
            <div style={{ width: '100%', height: 280 }}>
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={distribution}
                    dataKey="count"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={96}
                    paddingAngle={4}
                    label={({ name, percentage }) => `${name}: ${percentage}%`}
                  >
                    {distribution.map((entry) => (
                      <Cell key={entry.name} fill={COLORS[entry.name] || '#3b82f6'} />
                    ))}
                  </Pie>
                  <Tooltip formatter={(value, name) => [`${value} emails`, name]} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </section>

        <section className="card" aria-labelledby="volume-chart-heading">
          <div className="card-header">
            <div>
              <h2 id="volume-chart-heading" className="card-title">
                Volume by Class
              </h2>
              <p className="card-subtitle">Real-time counts stored in SQLite</p>
            </div>
          </div>

          {total === 0 ? (
            <div style={{ paddingBlock: '2.5rem', textAlign: 'center' }}>
              <p className="card-subtitle">Waiting for classification telemetry...</p>
            </div>
          ) : (
            <div style={{ width: '100%', height: 280 }}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={distribution} margin={{ top: 12, right: 16, left: 0, bottom: 8 }}>
                  <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                  <XAxis dataKey="name" />
                  <YAxis allowDecimals={false} />
                  <Tooltip formatter={(value) => [`${value} emails`, 'Count']} />
                  <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                    {distribution.map((entry) => (
                      <Cell key={entry.name} fill={COLORS[entry.name] || '#3b82f6'} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </section>
      </div>

      <section className="card" aria-labelledby="recent-activity-heading">
        <div className="card-header">
          <div>
            <h2 id="recent-activity-heading" className="card-title">
              Recent Activity
            </h2>
            <p className="card-subtitle">Latest 5 email inspections (privacy-masked previews)</p>
          </div>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => onNavigate('history')}
          >
            View All History
          </button>
        </div>

        {recent.length === 0 ? (
          <p className="card-subtitle">No emails have been analyzed yet. Try the Email Analyzer tab.</p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Verdict</th>
                  <th>Subject</th>
                  <th>Preview</th>
                  <th>Confidence</th>
                  <th>Analyzed At</th>
                </tr>
              </thead>
              <tbody>
                {recent.map((item) => (
                  <tr key={item.id}>
                    <td>
                      <span className={`badge ${item.prediction === 'Spam' ? 'spam' : 'ham'}`}>
                        {item.prediction === 'Spam' ? (
                          <AlertTriangle size={13} aria-hidden="true" />
                        ) : (
                          <ShieldCheck size={13} aria-hidden="true" />
                        )}
                        {item.prediction}
                      </span>
                    </td>
                    <td style={{ fontWeight: 600 }}>{item.subject}</td>
                    <td style={{ color: 'var(--text-secondary)', maxWidth: 360 }}>{item.body_preview}</td>
                    <td>{item.confidence.toFixed(2)}%</td>
                    <td style={{ whiteSpace: 'nowrap', color: 'var(--text-muted)' }}>
                      {new Date(item.timestamp).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
