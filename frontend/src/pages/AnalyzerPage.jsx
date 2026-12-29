import { useRef, useState } from 'react';
import {
  AlertCircle,
  Eraser,
  Send,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import { api } from '../services/api';

const SAMPLE_SPAM = {
  subject: 'URGENT: Claim your FREE $2,500 corporate reward voucher today!',
  body: 'Congratulations! Your email address has been selected for an exclusive limited-time cash bonus. Click http://rewards-verify.example.com within 24 hours to confirm your account details and claim your guaranteed payout now.',
};

const SAMPLE_HAM = {
  subject: 'Enron Gas Nomination — Meter #988291 Schedule Update',
  body: 'Hi Daren,\n\nPlease review the preliminary flow data for Monday and update daily volume allocations for meter #988291 before the 3:00 PM pipeline nomination deadline. Let me know if gas control needs any revised sheets.\n\nThanks,\nAmi',
};

export function AnalyzerPage({ onAnalyzed, onNotify }) {
  const [subject, setSubject] = useState('');
  const [body, setBody] = useState('');
  const [bodyError, setBodyError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState(null);
  const bodyRef = useRef(null);

  const validateBody = (val) => {
    if (!val.trim()) {
      return 'Please enter the email body content to analyze.';
    }
    if (val.length > 50000) {
      return 'Email body exceeds the 50,000-character limit.';
    }
    return '';
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const err = validateBody(body);
    if (err) {
      setBodyError(err);
      bodyRef.current?.focus();
      return;
    }

    setSubmitting(true);
    setBodyError('');
    try {
      const prediction = await api.predictEmail({ subject, body });
      setResult(prediction);
      onNotify(
        `Email classified as ${prediction.prediction} (${prediction.confidence.toFixed(1)}% confidence).`,
        prediction.is_spam ? 'info' : 'success'
      );
      onAnalyzed?.();
    } catch (error) {
      onNotify(error.message || 'Failed to analyze email.', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  const handleClear = () => {
    setSubject('');
    setBody('');
    setBodyError('');
    setResult(null);
  };

  const loadSample = (sample) => {
    setSubject(sample.subject);
    setBody(sample.body);
    setBodyError('');
    setResult(null);
  };

  return (
    <div className="grid-2">
      <section className="card" aria-labelledby="analyzer-form-heading">
        <div className="card-header">
          <div>
            <h2 id="analyzer-form-heading" className="card-title">
              Inspect Email Content
            </h2>
            <p className="card-subtitle">
              Provide a subject and body to run real-time NLP preprocessing and classification.
            </p>
          </div>
        </div>

        <div className="btn-row" style={{ marginBlockEnd: '1.25rem' }}>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => loadSample(SAMPLE_HAM)}
          >
            <Sparkles size={14} aria-hidden="true" />
            <span>Load Ham Example</span>
          </button>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => loadSample(SAMPLE_SPAM)}
          >
            <Sparkles size={14} aria-hidden="true" />
            <span>Load Spam Example</span>
          </button>
        </div>

        <form onSubmit={handleSubmit} noValidate aria-labelledby="analyzer-form-heading">
          <div className="form-group">
            <label htmlFor="email-subject" className="form-label">
              Email Subject <span className="form-hint">(optional)</span>
            </label>
            <input
              id="email-subject"
              name="subject"
              type="text"
              className="input"
              maxLength={500}
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              placeholder="e.g. Monthly invoice or Urgent reward notice"
              aria-describedby="subject-hint"
            />
            <span id="subject-hint" className="form-hint">
              Up to 500 characters. Combined with the body before TF-IDF feature extraction.
            </span>
          </div>

          <div className="form-group">
            <label htmlFor="email-body" className="form-label">
              Email Body <span aria-hidden="true">*</span>
            </label>
            <textarea
              ref={bodyRef}
              id="email-body"
              name="body"
              className="textarea"
              required
              maxLength={50000}
              value={body}
              aria-invalid={Boolean(bodyError)}
              aria-describedby={bodyError ? 'body-error body-hint' : 'body-hint'}
              onChange={(e) => {
                setBody(e.target.value);
                if (bodyError && e.target.value.trim()) {
                  setBodyError('');
                }
              }}
              onBlur={() => {
                if (body.length > 0) {
                  setBodyError(validateBody(body));
                }
              }}
              placeholder="Paste or type the email message body here..."
            />
            <span id="body-hint" className="form-hint">
              {body.length.toLocaleString()} / 50,000 characters
            </span>
            {bodyError && (
              <span id="body-error" className="form-error" role="alert">
                <AlertCircle size={15} aria-hidden="true" />
                <span>{bodyError}</span>
              </span>
            )}
          </div>

          <div className="btn-row">
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? (
                <>
                  <span className="spinner" aria-hidden="true" />
                  <span>Analyzing...</span>
                </>
              ) : (
                <>
                  <Send size={16} aria-hidden="true" />
                  <span>Analyze Email</span>
                </>
              )}
            </button>

            <button
              type="button"
              className="btn btn-secondary"
              onClick={handleClear}
              disabled={submitting && !subject && !body}
            >
              <Eraser size={16} aria-hidden="true" />
              <span>Clear Input</span>
            </button>
          </div>
        </form>
      </section>

      <section className="card" aria-labelledby="prediction-result-heading" aria-live="polite">
        <div className="card-header">
          <div>
            <h2 id="prediction-result-heading" className="card-title">
              Classification Result
            </h2>
            <p className="card-subtitle">Calibrated probability output from the active ML pipeline</p>
          </div>
        </div>

        {!result ? (
          <div style={{ paddingBlock: '3rem', textAlign: 'center', color: 'var(--text-muted)' }}>
            <ShieldCheck size={42} aria-hidden="true" style={{ opacity: 0.45, marginBottom: '0.75rem' }} />
            <p style={{ margin: 0 }}>
              Submit an email on the left to inspect its Spam/Ham prediction and confidence score.
            </p>
          </div>
        ) : (
          <div>
            <div className={`result-banner ${result.is_spam ? 'spam' : 'ham'}`}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '1rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                  {result.is_spam ? (
                    <ShieldAlert size={32} aria-hidden="true" style={{ color: 'var(--spam-fg)' }} />
                  ) : (
                    <ShieldCheck size={32} aria-hidden="true" style={{ color: 'var(--ham-fg)' }} />
                  )}
                  <div>
                    <div style={{ fontSize: '0.8125rem', fontWeight: 600, color: 'var(--text-secondary)' }}>
                      PREDICTED CLASSIFICATION
                    </div>
                    <div style={{ fontSize: '1.5rem', fontWeight: 800 }}>
                      {result.is_spam ? 'SPAM DETECTED' : 'LEGITIMATE (HAM)'}
                    </div>
                  </div>
                </div>
                <span className={`badge ${result.is_spam ? 'spam' : 'ham'}`}>
                  {result.confidence.toFixed(2)}% Confidence
                </span>
              </div>

              <div className="confidence-bar-track" aria-label={`Confidence ${result.confidence}%`}>
                <div
                  className={`confidence-bar-fill ${result.is_spam ? 'spam' : 'ham'}`}
                  style={{ width: `${Math.min(100, Math.max(0, result.confidence))}%` }}
                />
              </div>
              <p style={{ margin: 0, fontSize: '0.875rem', color: 'var(--text-secondary)' }}>
                {result.is_spam
                  ? 'This message exhibits linguistic patterns strongly associated with spam or unsolicited campaigns.'
                  : 'This message aligns with legitimate correspondence patterns in the evaluation model.'}
              </p>
            </div>

            <div className="table-wrap">
              <table className="data-table">
                <tbody>
                  <tr>
                    <th>Model Used</th>
                    <td>{result.model_name}</td>
                  </tr>
                  <tr>
                    <th>Spam Probability</th>
                    <td>{(result.spam_probability * 100).toFixed(2)}%</td>
                  </tr>
                  <tr>
                    <th>Ham Probability</th>
                    <td>{(result.ham_probability * 100).toFixed(2)}%</td>
                  </tr>
                  <tr>
                    <th>Stored Subject</th>
                    <td>{result.subject}</td>
                  </tr>
                  <tr>
                    <th>Timestamp</th>
                    <td>{new Date(result.timestamp).toLocaleString()}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
