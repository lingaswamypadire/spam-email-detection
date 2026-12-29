# SpamShield AI — Intelligent Spam Email Detection System

SpamShield AI is an end-to-end Natural Language Processing (NLP) and Machine Learning web application that classifies emails as **Spam** or **Ham (Not Spam)** in real time, providing calibrated confidence scores, live analytics, model benchmarking visualizations, and privacy-conscious SQLite audit persistence.

---

## 1. Project Overview

SpamShield AI bridges reproducible ML experimentation with production full-stack engineering:

- **NLP & ML Pipeline:** Leakage-free text cleaning, NLTK tokenization, English stopword filtering, WordNet lemmatization, TF-IDF unigram/bigram vectorization, and multi-model benchmarking serialized with Joblib.
- **FastAPI Backend:** Validated REST endpoints, OpenAPI/Swagger documentation, structured logging, safe error handling, and SQLite persistence.
- **React + Vite Dashboard:** SaaS-style multi-page UI with dark/light/system theme support, interactive Recharts visualizations, live email inspection, and searchable history.
- **Containerized & Tested:** Ready for single-command deployment via Docker Compose and automated CI testing via GitHub Actions.

---

## 2. Problem Statement

Unsolicited spam and phishing emails degrade productivity and expose organizations to credential theft, malware, and financial fraud. Simple rule-based keyword filters struggle to generalize against evolving obfuscation tactics and frequently misclassify legitimate correspondence (false positives).

---

## 3. Objectives

1. Build a leakage-free NLP preprocessing and TF-IDF feature extraction pipeline tailored to email subject and body text.
2. Train, cross-validate, and benchmark four classification algorithms (`Multinomial Naive Bayes`, `Logistic Regression`, `Support Vector Machine`, `Random Forest`) using F1-score, ROC-AUC, Precision, Recall, and Confusion Matrices rather than accuracy alone.
3. Expose the selected production pipeline through a secure, documented FastAPI REST API backed by SQLite.
4. Deliver a responsive React dashboard with real-time email analysis, model comparison charts, and privacy-preserving history tracking.

---

## 4. Features

- **Real-Time Email Analyzer:** Inspect email subject + body with calibrated Spam/Ham probabilities, confidence progress indicators, and one-click Spam/Ham test samples.
- **Live Security Dashboard:** Track total emails analyzed, Spam vs. Ham counts, spam detection rate, Recharts distribution charts, and recent activity.
- **Model Performance Explorer:** Compare all 4 trained classifiers across Accuracy, Precision, Recall, F1-Score, ROC-AUC, interactive Confusion Matrix inspection, and ROC curves.
- **Privacy-Conscious History Log:** Search and filter past classifications stored in SQLite without retaining full raw email bodies.
- **Dark / Light / System Theme:** Honors OS color scheme via CSS `light-dark()` with persistent user override and FOUC prevention.

---

## 5. Architecture Diagram

```mermaid
flowchart LR
    User["User Browser (React + Vite)"] -->|"HTTP /api/*"| Nginx["Nginx Reverse Proxy / Vite Dev"]
    Nginx -->|"REST JSON"| API["FastAPI Backend"]
    API -->|"Inference"| Pipeline["Joblib Pipeline (Cleaner -> TF-IDF -> Calibrated SVM)"]
    API -->|"Read / Write Redacted Logs"| DB[("SQLite (WAL Mode)")]
    ML["ML Training Pipeline (ml/train.py)"] -->|"Exports .joblib & metrics JSON"| Pipeline
```

---

## 6. Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Machine Learning & NLP** | Python 3.11+, NumPy, Pandas, Scikit-learn, NLTK, Matplotlib, Seaborn, Joblib |
| **Backend API** | FastAPI, Pydantic v2, Uvicorn, Swagger UI / OpenAPI |
| **Frontend UI** | React 18, Vite 6, Recharts, Lucide React, CSS3 (`light-dark()`) |
| **Database** | SQLite 3 (WAL mode, parameterized queries) |
| **Testing & DevOps** | Pytest, pytest-asyncio, httpx, Vitest, React Testing Library, Docker, Docker Compose, GitHub Actions |

---

## 7. Dataset Source

- **Dataset:** Public **Enron-Spam Email Dataset** (`ml/data/spam_ham_dataset.csv`), containing real email `Subject:` + body messages labeled `ham` (`0`) or `spam` (`1`).
- **Cleaning & Deduplication (`ml/preprocessing.py`, `ml/eda.py`):**
  - Raw records: **5,171**
  - Missing values: **0**
  - Empty records after stripping `Subject:` prefix: **16** removed
  - Exact text duplicates removed before splitting (preventing train/test leakage): **163** removed
  - Clean deduplicated dataset: **4,992 emails** (**3,531 Ham [70.73%]** / **1,461 Spam [29.27%]**)
- **Stratified Split (`RANDOM_SEED = 42`, 80/20):**
  - Training set: **3,993 emails** (2,824 Ham, 1,169 Spam)
  - Held-out test set: **999 emails** (707 Ham, 292 Spam)

---

## 8. ML Workflow

1. **Data Validation & Deduplication:** Validate required columns, drop nulls/empty rows, and deduplicate on normalized email text prior to splitting.
2. **Stratified Split:** Split into 80% train / 20% test with `stratify=label_num` and `random_state=42`.
3. **NLP Text Preprocessing:**
   - Decode HTML entities and strip `Subject:` prefix.
   - Normalize URLs (`urltoken`) and email addresses (`emailtoken`).
   - Lowercase conversion and non-alphanumeric cleanup.
   - NLTK `word_tokenize`, English stopword removal, and `WordNetLemmatizer`.
4. **TF-IDF Feature Extraction:** Fit `TfidfVectorizer(ngram_range=(1, 2), max_features=20000, min_df=2, max_df=0.95, sublinear_tf=True)` strictly on the training corpus (`20,000` features).
5. **Model Training & 5-Fold Stratified CV:** Train all 4 models with isolated per-fold TF-IDF fitting during cross-validation.
6. **Selection & Serialization:** Select the winning model using **F1-Score (Spam class)** and **ROC-AUC** with **Precision** as tie-breaker (minimizing false spam flags on legitimate emails), then serialize the end-to-end `Pipeline` via Joblib.

---

## 9. Model Comparison Results

All results below were measured on the held-out stratified test set (`n = 999`: 707 Ham, 292 Spam) and 5-fold stratified cross-validation on the training set (`n = 3,993`):

| Model | Accuracy | Precision | Recall | F1-Score | ROC-AUC | 5-Fold CV F1 (mean ± std) | Confusion Matrix (TN / FP / FN / TP) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Support Vector Machine** *(Selected)* | **98.60%** | **96.64%** | **98.63%** | **97.63%** | **99.82%** | **98.08% ± 0.52%** | `697 / 10 / 4 / 288` |
| Logistic Regression | 98.10% | 95.96% | 97.60% | 96.77% | 99.69% | 97.26% ± 0.78% | `695 / 12 / 7 / 285` |
| Random Forest | 96.90% | 91.43% | 98.63% | 94.89% | 99.60% | 96.07% ± 0.76% | `680 / 27 / 4 / 288` |
| Multinomial Naive Bayes | 96.50% | 91.86% | 96.58% | 94.16% | 99.28% | 95.17% ± 0.95% | `682 / 25 / 10 / 282` |

> **Selection Rationale:** `CalibratedClassifierCV(LinearSVC)` achieved the highest F1-score (`0.9763`), highest ROC-AUC (`0.9982`), and highest Precision (`0.9664`), producing only 10 false positives out of 707 legitimate emails while catching 288 of 292 spam emails.

---

## 10. Installation Instructions

### Prerequisites
- Python 3.11+
- Node.js 20+
- Docker & Docker Compose (optional, for containerized deployment)

### Local Setup

```bash
# 1. Create and activate virtual environment
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

# 2. Install Python dependencies
pip install -r backend/requirements.txt matplotlib seaborn

# 3. Download NLTK corpora
python -m nltk.downloader stopwords wordnet punkt punkt_tab omw-1.4

# 4. Install frontend dependencies
cd frontend
npm install
cd ..
```

---

## 11. Execution Instructions

### Option A: Run with Docker Compose (Recommended)

```bash
docker compose up --build
```

- Frontend Dashboard: `http://localhost:3000`
- Backend API: `http://localhost:8000`
- Swagger API Docs: `http://localhost:8000/docs`

### Option B: Run Locally for Development

```bash
# (Optional) Re-run EDA and model training pipeline
python ml/train.py

# Terminal 1: Start FastAPI backend
uvicorn backend.app.main:app --reload --port 8000

# Terminal 2: Start React Vite frontend
cd frontend
npm run dev
```

Open `http://localhost:5173` in your browser.

### Run Automated Tests

```bash
# Backend + ML tests
pytest -v

# Frontend unit & integration tests
cd frontend
npm test
```

---

## 12. API Documentation

Interactive Swagger UI is served at `/docs` and ReDoc at `/redoc`.

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Returns backend health, loaded ML model status, and SQLite connectivity. |
| `POST` | `/api/predict` | Accepts `{ "subject": "...", "body": "..." }`; returns `prediction` (`Spam`\|`Ham`), `confidence`, probabilities, and redacted preview. |
| `GET` | `/api/analytics` | Returns aggregate counts, spam detection percentage, average confidence, class distribution, and recent 5 predictions. |
| `GET` | `/api/models/metrics` | Returns benchmark metrics, confusion matrices, ROC curves, and dataset summary for all 4 classifiers. |
| `GET` | `/api/history` | Supports `?search=...&classification=all|spam|ham&limit=100` to query stored analyses. |
| `POST` | `/api/history/clear` | Deletes all persisted analysis records from SQLite. |

---

## 13. Visualizations & Application Views

Generated EDA & evaluation plots are saved in `docs/figures/`:
- [Class Distribution](docs/figures/class_distribution.png)
- [Text Length Distribution](docs/figures/text_length_distribution.png)
- [Top Preprocessed Tokens by Class](docs/figures/top_tokens_by_class.png)
- [Model Performance Comparison](docs/figures/model_comparison.png)
- [Confusion Matrices](docs/figures/confusion_matrices.png)
- [ROC Curves](docs/figures/roc_curves.png)

Web Dashboard Pages:
1. **Dashboard:** Total analyzed count, Spam/Ham counts, Spam percentage, distribution charts, and recent activity table.
2. **Email Analyzer:** Subject + body form with validation, Spam/Ham sample loaders, confidence meter, and probability breakdown.
3. **Model Performance:** Multi-model Recharts bar comparison, ROC curve chart, benchmark table, and interactive confusion matrix selector.
4. **Email History:** Searchable, filterable audit table with confirmation-gated history clearing.
5. **About Project:** Architecture, NLP workflow, dataset provenance, and privacy/retention details.

---

## 14. Privacy, Limitations & Future Enhancements

### Privacy & Data Retention Limitations
- Raw email bodies are classified transiently in memory and **never persisted** in SQLite.
- Stored history rows save only a truncated preview (up to 220 characters) with email addresses (`[redacted-email]`) and long numeric identifiers (`[redacted-number]`) masked, plus a SHA-256 content digest.
- History retention is capped at 500 recent records (`SPAMSHIELD_MAX_HISTORY`), and users can clear all records at any time.
- **Dataset Limitation:** Because legitimate ham samples in Enron-Spam originate from corporate energy-trading emails, production deployment on modern personal inboxes requires periodic retraining with contemporary phishing/ham corpora.

### Future Enhancements
- Token-level explainability highlighting top TF-IDF n-grams contributing to each prediction.
- Transformer-based fine-tuning (e.g., DistilBERT) alongside classical linear baselines for multilingual phishing detection.
- Rate limiting and API key authentication for multi-tenant deployments.
