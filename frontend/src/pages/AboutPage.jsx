export function AboutPage({ metricsData }) {
  const dataset = metricsData?.dataset_summary;
  const cleaning = dataset?.cleaning;
  const split = dataset?.split;
  const meta = metricsData?.model_metadata;

  return (
    <div className="grid-2">
      <section className="card" aria-labelledby="about-overview-heading">
        <h2 id="about-overview-heading" className="card-title">
          Project Overview
        </h2>
        <p style={{ color: 'var(--text-secondary)' }}>
          <strong>SpamShield AI</strong> is an end-to-end NLP and Machine Learning web application
          designed to detect unsolicited and malicious spam emails in real time. It separates
          model experimentation, REST API serving, SQLite persistence, and a responsive React
          analytics dashboard into modular production-grade layers.
        </p>

        <h3 className="card-title" style={{ marginTop: '1.25rem' }}>
          Technology Stack
        </h3>
        <div className="table-wrap" style={{ marginTop: '0.5rem' }}>
          <table className="data-table">
            <tbody>
              <tr>
                <th>ML &amp; NLP</th>
                <td>Python, NumPy, Pandas, Scikit-learn, NLTK (WordNet Lemmatizer, Stopwords), TF-IDF (1–2 n-grams), Joblib</td>
              </tr>
              <tr>
                <th>Backend API</th>
                <td>FastAPI, Pydantic v2 validation, Uvicorn, Swagger/OpenAPI documentation</td>
              </tr>
              <tr>
                <th>Frontend UI</th>
                <td>React 18, Vite, Recharts, Lucide Icons, CSS light-dark() theming</td>
              </tr>
              <tr>
                <th>Persistence &amp; DevOps</th>
                <td>SQLite, Pytest, Vitest, Docker, Docker Compose, GitHub Actions CI</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section className="card" aria-labelledby="about-pipeline-heading">
        <h2 id="about-pipeline-heading" className="card-title">
          Leakage-Free ML Pipeline
        </h2>
        <ol style={{ color: 'var(--text-secondary)', paddingInlineStart: '1.25rem', lineHeight: 1.75 }}>
          <li>
            <strong>Data Cleaning &amp; Deduplication:</strong> Stripped raw <code>Subject:</code>{' '}
            prefixes, removed empty records ({cleaning?.empty_rows_removed ?? '—'}) and exact text
            duplicates ({cleaning?.duplicates_removed ?? '—'}) before splitting so identical emails
            never appear in both train and test sets.
          </li>
          <li>
            <strong>Stratified Train/Test Split:</strong> 80/20 stratified split (seed{' '}
            {split?.random_seed ?? 42}): {split?.train_rows ?? '—'} training emails and{' '}
            {split?.test_rows ?? '—'} held-out test emails.
          </li>
          <li>
            <strong>NLP Normalization:</strong> HTML unescaping, URL/email token normalization,
            lowercasing, NLTK tokenization, English stopword filtering, and WordNet lemmatization.
          </li>
          <li>
            <strong>TF-IDF Feature Extraction:</strong> Fit strictly on training texts (unigrams +
            bigrams, <code>max_features=20,000</code>, <code>sublinear_tf=True</code>).
          </li>
          <li>
            <strong>Multi-Model Selection:</strong> Benchmarked Multinomial Naive Bayes, Logistic
            Regression, Calibrated Linear SVM, and Random Forest using 5-fold CV and held-out
            F1-Score, ROC-AUC, and Precision. Selected:{' '}
            <strong>{meta?.best_model ?? 'Support Vector Machine'}</strong>.
          </li>
        </ol>
      </section>

      <section className="card" aria-labelledby="about-dataset-heading">
        <h2 id="about-dataset-heading" className="card-title">
          Dataset Provenance &amp; Statistics
        </h2>
        <p style={{ color: 'var(--text-secondary)' }}>
          Trained and evaluated on the public <strong>{dataset?.dataset_name ?? 'Enron-Spam Email Dataset'}</strong>{' '}
          containing authentic corporate ham emails and labeled spam messages.
        </p>
        {cleaning && (
          <div className="table-wrap">
            <table className="data-table">
              <tbody>
                <tr>
                  <th>Raw Records</th>
                  <td>{cleaning.raw_rows.toLocaleString()}</td>
                </tr>
                <tr>
                  <th>Deduplicated Clean Emails</th>
                  <td>{cleaning.clean_rows.toLocaleString()}</td>
                </tr>
                <tr>
                  <th>Ham (Legitimate)</th>
                  <td>
                    {cleaning.ham_count.toLocaleString()} ({cleaning.ham_percentage}%)
                  </td>
                </tr>
                <tr>
                  <th>Spam</th>
                  <td>
                    {cleaning.spam_count.toLocaleString()} ({cleaning.spam_percentage}%)
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="card" aria-labelledby="about-privacy-heading">
        <h2 id="about-privacy-heading" className="card-title">
          Privacy &amp; Data Retention Limitations
        </h2>
        <p style={{ color: 'var(--text-secondary)' }}>
          Email payloads frequently contain personally identifiable information (PII), internal
          links, or confidential correspondence. To minimize sensitive data exposure:
        </p>
        <ul style={{ color: 'var(--text-secondary)', paddingInlineStart: '1.25rem', lineHeight: 1.75 }}>
          <li>
            Full raw email bodies are classified transiently in memory and are{' '}
            <strong>never persisted</strong> to SQLite.
          </li>
          <li>
            Only a length-bounded preview (up to 220 characters) with email addresses and long
            numeric identifiers masked (<code>[redacted-email]</code>,{' '}
            <code>[redacted-number]</code>) plus a SHA-256 digest are stored.
          </li>
          <li>
            History storage is capped (default 500 recent records) and users can purge all stored
            entries immediately via the History page or <code>POST /api/history/clear</code>.
          </li>
          <li>
            <strong>Dataset Limitation:</strong> Because Enron-Spam ham emails originate from
            corporate energy-trading correspondence, real-world deployment on modern personal
            inboxes would benefit from periodic retraining on newer phishing and marketing corpora.
          </li>
        </ul>
      </section>
    </div>
  );
}
