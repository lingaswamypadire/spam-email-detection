import { useEffect, useState } from 'react';
import { AlertTriangle, Search, ShieldCheck, Trash2 } from 'lucide-react';
import { api } from '../services/api';

export function HistoryPage({ refreshToken, onCleared, onNotify }) {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [classification, setClassification] = useState('all');
  const [confirmClear, setConfirmClear] = useState(false);

  const loadHistory = async (searchText = search, filterCls = classification) => {
    setLoading(true);
    try {
      const data = await api.getHistory({
        search: searchText,
        classification: filterCls,
        limit: 200,
      });
      setItems(data.items || []);
    } catch (error) {
      onNotify(error.message || 'Failed to load email history.', 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHistory(search, classification);
  }, [refreshToken]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    loadHistory(search, classification);
  };

  const handleClear = async () => {
    try {
      const res = await api.clearHistory();
      setItems([]);
      setConfirmClear(false);
      onNotify(`Cleared ${res.deleted_count} history record(s).`, 'success');
      onCleared?.();
    } catch (error) {
      onNotify(error.message || 'Failed to clear history.', 'error');
    }
  };

  return (
    <section className="card" aria-labelledby="history-heading">
      <div className="card-header" style={{ flexWrap: 'wrap' }}>
        <div>
          <h2 id="history-heading" className="card-title">
            Analyzed Email Log
          </h2>
          <p className="card-subtitle">
            Stores redacted previews and timestamps in SQLite without retaining full raw bodies.
          </p>
        </div>

        <div className="btn-row">
          {!confirmClear ? (
            <button
              type="button"
              className="btn btn-danger btn-sm"
              disabled={items.length === 0}
              onClick={() => setConfirmClear(true)}
            >
              <Trash2 size={15} aria-hidden="true" />
              <span>Clear History</span>
            </button>
          ) : (
            <div className="btn-row">
              <button type="button" className="btn btn-danger btn-sm" onClick={handleClear}>
                Confirm Clear All
              </button>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => setConfirmClear(false)}
              >
                Cancel
              </button>
            </div>
          )}
        </div>
      </div>

      <div role="search" style={{ marginBlockEnd: '1.25rem' }}>
        <form onSubmit={handleSearchSubmit} className="btn-row" style={{ alignItems: 'flex-end' }}>
          <div style={{ flex: '1 1 260px' }}>
            <label htmlFor="history-search" className="form-label" style={{ display: 'block', marginBottom: '0.35rem' }}>
              Search Subject or Preview
            </label>
            <input
              id="history-search"
              name="search"
              type="search"
              className="input"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search keywords..."
            />
          </div>

          <div style={{ minWidth: 180 }}>
            <label htmlFor="history-filter" className="form-label" style={{ display: 'block', marginBottom: '0.35rem' }}>
              Classification Filter
            </label>
            <select
              id="history-filter"
              name="classification"
              className="select"
              value={classification}
              onChange={(e) => {
                const next = e.target.value;
                setClassification(next);
                loadHistory(search, next);
              }}
            >
              <option value="all">All Results</option>
              <option value="spam">Spam Only</option>
              <option value="ham">Ham Only</option>
            </select>
          </div>

          <button type="submit" className="btn btn-primary">
            <Search size={16} aria-hidden="true" />
            <span>Filter</span>
          </button>
        </form>
      </div>

      {loading ? (
        <div className="btn-row" role="status">
          <span className="spinner" aria-hidden="true" />
          <span>Loading history...</span>
        </div>
      ) : items.length === 0 ? (
        <p className="card-subtitle" style={{ paddingBlock: '1.5rem' }}>
          No matching email analysis records found.
        </p>
      ) : (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Classification</th>
                <th>Subject</th>
                <th>Redacted Preview</th>
                <th>Confidence</th>
                <th>Model</th>
                <th>Timestamp</th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.id}>
                  <td>#{item.id}</td>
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
                  <td style={{ color: 'var(--text-secondary)', maxWidth: 340 }}>{item.body_preview}</td>
                  <td>{item.confidence.toFixed(2)}%</td>
                  <td>{item.model_name}</td>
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
  );
}
