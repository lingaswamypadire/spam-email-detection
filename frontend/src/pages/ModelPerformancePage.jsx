import { useEffect, useState } from 'react';
import { Award } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

const ROC_COLORS = ['#2563eb', '#10b981', '#ef4444', '#f59e0b'];

export function ModelPerformancePage({ metricsData, loading }) {
  const models = metricsData?.models ?? [];
  const [selectedModelName, setSelectedModelName] = useState('');

  useEffect(() => {
    if (metricsData?.best_model && !selectedModelName) {
      setSelectedModelName(metricsData.best_model);
    }
  }, [metricsData, selectedModelName]);

  if (loading && !metricsData) {
    return (
      <div className="card" role="status">
        <div className="btn-row">
          <span className="spinner" aria-hidden="true" />
          <span>Loading model evaluation benchmarks...</span>
        </div>
      </div>
    );
  }

  if (!models.length) {
    return (
      <div className="card">
        <p className="card-subtitle">Model metrics unavailable. Ensure training pipeline artifacts exist.</p>
      </div>
    );
  }

  const activeModel = models.find((m) => m.model_name === selectedModelName) || models[0];
  const cm = activeModel?.confusion_matrix;

  const comparisonData = models.map((m) => ({
    name: m.model_name.replace('Multinomial ', ''),
    Accuracy: Number((m.accuracy * 100).toFixed(2)),
    Precision: Number((m.precision * 100).toFixed(2)),
    Recall: Number((m.recall * 100).toFixed(2)),
    'F1-Score': Number((m.f1_score * 100).toFixed(2)),
    'ROC-AUC': Number((m.roc_auc * 100).toFixed(2)),
  }));

  // Build unified ROC points array keyed by common FPR grid for multi-series LineChart
  const rocGrid = Array.from({ length: 21 }, (_, idx) => Number((idx * 0.05).toFixed(2)));
  const rocData = rocGrid.map((fprTarget) => {
    const point = { fpr: fprTarget };
    models.forEach((m) => {
      const curve = m.roc_curve || [];
      let closest = curve[0] || { tpr: 0 };
      let bestDist = Infinity;
      for (const c of curve) {
        const dist = Math.abs(c.fpr - fprTarget);
        if (dist < bestDist) {
          bestDist = dist;
          closest = c;
        }
      }
      point[m.model_name] = Number((closest.tpr * 100).toFixed(2));
    });
    return point;
  });

  return (
    <div>
      <section className="card" style={{ marginBlockEnd: '1.5rem' }} aria-labelledby="best-model-heading">
        <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: '1rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.85rem' }}>
            <span className="stat-icon">
              <Award size={20} aria-hidden="true" />
            </span>
            <div>
              <h2 id="best-model-heading" className="card-title">
                Selected Production Model: {metricsData.best_model}
              </h2>
              <p className="card-subtitle">{metricsData.selection_criteria}</p>
            </div>
          </div>
          <span className="badge info">
            Stratified Test Set: {metricsData?.model_metadata?.test_samples ?? 'N/A'} emails
          </span>
        </div>
      </section>

      <div className="grid-2">
        <section className="card" aria-labelledby="metrics-bar-heading">
          <div className="card-header">
            <div>
              <h2 id="metrics-bar-heading" className="card-title">
                Model Metric Comparison (%)
              </h2>
              <p className="card-subtitle">Accuracy, Precision, Recall, F1-Score, and ROC-AUC</p>
            </div>
          </div>
          <div style={{ width: '100%', height: 320 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={comparisonData} margin={{ top: 10, right: 10, left: 0, bottom: 20 }}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                <YAxis domain={[85, 100]} unit="%" />
                <Tooltip formatter={(v) => `${v}%`} />
                <Legend />
                <Bar dataKey="Accuracy" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Precision" fill="#10b981" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Recall" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                <Bar dataKey="F1-Score" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="card" aria-labelledby="roc-chart-heading">
          <div className="card-header">
            <div>
              <h2 id="roc-chart-heading" className="card-title">
                ROC Curves (TPR vs FPR)
              </h2>
              <p className="card-subtitle">True Positive Rate across False Positive thresholds (%)</p>
            </div>
          </div>
          <div style={{ width: '100%', height: 320 }}>
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={rocData} margin={{ top: 10, right: 16, left: 0, bottom: 20 }}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                <XAxis
                  dataKey="fpr"
                  label={{ value: 'False Positive Rate', position: 'insideBottom', offset: -10 }}
                />
                <YAxis domain={[0, 100]} unit="%" />
                <Tooltip formatter={(v) => `${v}%`} />
                <Legend />
                {models.map((m, idx) => (
                  <Line
                    key={m.model_name}
                    type="monotone"
                    dataKey={m.model_name}
                    stroke={ROC_COLORS[idx % ROC_COLORS.length]}
                    strokeWidth={2.5}
                    dot={false}
                  />
                ))}
              </LineChart>
            </ResponsiveContainer>
          </div>
        </section>
      </div>

      <div className="grid-2">
        <section className="card" aria-labelledby="benchmark-table-heading">
          <div className="card-header">
            <div>
              <h2 id="benchmark-table-heading" className="card-title">
                Evaluation Benchmark Table
              </h2>
              <p className="card-subtitle">Held-out test set + 5-fold stratified CV on training set</p>
            </div>
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Classifier</th>
                  <th>Accuracy</th>
                  <th>Precision</th>
                  <th>Recall</th>
                  <th>F1-Score</th>
                  <th>ROC-AUC</th>
                  <th>5-Fold CV F1</th>
                </tr>
              </thead>
              <tbody>
                {models.map((m) => (
                  <tr key={m.model_name}>
                    <td style={{ fontWeight: 600 }}>
                      {m.model_name}{' '}
                      {m.model_name === metricsData.best_model && (
                        <span className="badge info">Selected</span>
                      )}
                    </td>
                    <td>{(m.accuracy * 100).toFixed(2)}%</td>
                    <td>{(m.precision * 100).toFixed(2)}%</td>
                    <td>{(m.recall * 100).toFixed(2)}%</td>
                    <td>
                      <strong>{(m.f1_score * 100).toFixed(2)}%</strong>
                    </td>
                    <td>{(m.roc_auc * 100).toFixed(2)}%</td>
                    <td>
                      {(m.cv_f1_mean * 100).toFixed(2)}% ± {(m.cv_f1_std * 100).toFixed(2)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="card" aria-labelledby="cm-heading">
          <div className="card-header">
            <div>
              <h2 id="cm-heading" className="card-title">
                Confusion Matrix Inspector
              </h2>
              <p className="card-subtitle">Select a classifier to inspect True/False predictions</p>
            </div>
          </div>

          <fieldset style={{ border: 'none', padding: 0, margin: '0 0 1rem 0' }}>
            <legend className="visually-hidden">Select model for confusion matrix</legend>
            <div className="btn-row">
              {models.map((m) => (
                <button
                  key={m.model_name}
                  type="button"
                  className={`btn btn-sm ${
                    activeModel.model_name === m.model_name ? 'btn-primary' : 'btn-secondary'
                  }`}
                  aria-pressed={activeModel.model_name === m.model_name}
                  onClick={() => setSelectedModelName(m.model_name)}
                >
                  {m.model_name}
                </button>
              ))}
            </div>
          </fieldset>

          {cm && (
            <div className="cm-grid" role="table" aria-label={`Confusion matrix for ${activeModel.model_name}`}>
              <div />
              <div style={{ textAlign: 'center', fontWeight: 600, fontSize: '0.85rem' }}>
                Predicted Ham
              </div>
              <div style={{ textAlign: 'center', fontWeight: 600, fontSize: '0.85rem' }}>
                Predicted Spam
              </div>

              <div style={{ fontWeight: 600, fontSize: '0.85rem' }}>Actual Ham</div>
              <div className="cm-cell diag">
                <span className="cm-num">{cm.tn}</span>
                <span className="cm-label">True Negative</span>
              </div>
              <div className="cm-cell off">
                <span className="cm-num">{cm.fp}</span>
                <span className="cm-label">False Positive</span>
              </div>

              <div style={{ fontWeight: 600, fontSize: '0.85rem' }}>Actual Spam</div>
              <div className="cm-cell off">
                <span className="cm-num">{cm.fn}</span>
                <span className="cm-label">False Negative</span>
              </div>
              <div className="cm-cell diag">
                <span className="cm-num">{cm.tp}</span>
                <span className="cm-label">True Positive</span>
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
