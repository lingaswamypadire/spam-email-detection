"""SQLite persistence repository for SpamShield AI prediction history."""

from __future__ import annotations

import logging
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

from backend.app.models.domain import EmailAnalysisRecord

logger = logging.getLogger(__name__)


class SqliteHistoryRepository:
    """Thread-safe SQLite repository storing privacy-conscious email analysis records."""

    def __init__(self, db_path: str | Path, max_records: int = 500) -> None:
        self.db_path = Path(db_path)
        self.max_records = max_records
        self._lock = Lock()
        self.init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self) -> None:
        """Create database directory, schema, and indexes if they do not exist."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with self._lock, closing(self._connect()) as conn:
                conn.execute("PRAGMA journal_mode=WAL;")
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS email_analyses (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        subject TEXT NOT NULL,
                        body_preview TEXT NOT NULL,
                        content_sha256 TEXT NOT NULL,
                        prediction TEXT NOT NULL CHECK (prediction IN ('Spam', 'Ham')),
                        confidence REAL NOT NULL,
                        spam_probability REAL NOT NULL,
                        ham_probability REAL NOT NULL,
                        model_name TEXT NOT NULL,
                        timestamp TEXT NOT NULL
                    );
                    """
                )
                conn.execute(
                    "CREATE INDEX IF NOT EXISTS idx_email_analyses_id ON email_analyses (id DESC);"
                )
                conn.execute(
                    "CREATE INDEX IF NOT EXISTS idx_email_analyses_prediction ON email_analyses (prediction);"
                )
                conn.commit()
        except sqlite3.Error:
            logger.exception("Failed to initialize SQLite database at %s", self.db_path)
            raise

    def is_connected(self) -> bool:
        """Verify SQLite database responsiveness."""
        try:
            with self._lock, closing(self._connect()) as conn:
                conn.execute("SELECT 1;").fetchone()
            return True
        except sqlite3.Error:
            logger.exception("SQLite health check failed.")
            return False

    @staticmethod
    def _row_to_record(row: sqlite3.Row) -> EmailAnalysisRecord:
        return EmailAnalysisRecord(
            id=int(row["id"]),
            subject=str(row["subject"]),
            body_preview=str(row["body_preview"]),
            content_sha256=str(row["content_sha256"]),
            prediction=str(row["prediction"]),
            confidence=float(row["confidence"]),
            spam_probability=float(row["spam_probability"]),
            ham_probability=float(row["ham_probability"]),
            model_name=str(row["model_name"]),
            timestamp=str(row["timestamp"]),
        )

    def add_record(
        self,
        subject: str,
        body_preview: str,
        content_sha256: str,
        prediction: str,
        confidence: float,
        spam_probability: float,
        ham_probability: float,
        model_name: str,
    ) -> EmailAnalysisRecord:
        """Insert a classified email record and enforce retention cap."""
        timestamp = datetime.now(timezone.utc).isoformat()
        try:
            with self._lock, closing(self._connect()) as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO email_analyses (
                        subject, body_preview, content_sha256,
                        prediction, confidence, spam_probability,
                        ham_probability, model_name, timestamp
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        subject,
                        body_preview,
                        content_sha256,
                        prediction,
                        confidence,
                        spam_probability,
                        ham_probability,
                        model_name,
                        timestamp,
                    ),
                )
                record_id = int(cursor.lastrowid)

                if self.max_records > 0:
                    conn.execute(
                        """
                        DELETE FROM email_analyses
                        WHERE id NOT IN (
                            SELECT id FROM email_analyses
                            ORDER BY id DESC
                            LIMIT ?
                        );
                        """,
                        (self.max_records,),
                    )
                conn.commit()
        except sqlite3.Error:
            logger.exception("Failed to insert analysis record into SQLite.")
            raise

        return EmailAnalysisRecord(
            id=record_id,
            subject=subject,
            body_preview=body_preview,
            content_sha256=content_sha256,
            prediction=prediction,
            confidence=confidence,
            spam_probability=spam_probability,
            ham_probability=ham_probability,
            model_name=model_name,
            timestamp=timestamp,
        )

    def list_records(
        self,
        search: str | None = None,
        classification: str | None = None,
        limit: int = 100,
    ) -> list[EmailAnalysisRecord]:
        """Query stored records newest-first with optional search and class filter."""
        clauses: list[str] = []
        params: list[object] = []

        if classification and classification.lower() in {"spam", "ham"}:
            clauses.append("LOWER(prediction) = ?")
            params.append(classification.lower())

        if search and search.strip():
            pattern = f"%{search.strip()}%"
            clauses.append("(LOWER(subject) LIKE LOWER(?) OR LOWER(body_preview) LIKE LOWER(?))")
            params.extend([pattern, pattern])

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        query = f"""
            SELECT id, subject, body_preview, content_sha256, prediction,
                   confidence, spam_probability, ham_probability, model_name, timestamp
            FROM email_analyses
            {where_sql}
            ORDER BY id DESC
            LIMIT ?;
        """
        params.append(limit)

        try:
            with self._lock, closing(self._connect()) as conn:
                rows = conn.execute(query, params).fetchall()
            return [self._row_to_record(r) for r in rows]
        except sqlite3.Error:
            logger.exception("Failed to query analysis history from SQLite.")
            raise

    def get_analytics(self) -> dict:
        """Compute aggregate counts, percentages, and latest 5 records."""
        try:
            with self._lock, closing(self._connect()) as conn:
                agg = conn.execute(
                    """
                    SELECT
                        COUNT(*) AS total,
                        COALESCE(SUM(CASE WHEN prediction = 'Spam' THEN 1 ELSE 0 END), 0) AS spam_count,
                        COALESCE(SUM(CASE WHEN prediction = 'Ham' THEN 1 ELSE 0 END), 0) AS ham_count,
                        COALESCE(AVG(confidence), 0.0) AS avg_confidence
                    FROM email_analyses;
                    """
                ).fetchone()
                recent_rows = conn.execute(
                    """
                    SELECT id, subject, body_preview, content_sha256, prediction,
                           confidence, spam_probability, ham_probability, model_name, timestamp
                    FROM email_analyses
                    ORDER BY id DESC
                    LIMIT 5;
                    """
                ).fetchall()
        except sqlite3.Error:
            logger.exception("Failed to compute analytics from SQLite.")
            raise

        total = int(agg["total"]) if agg else 0
        spam_count = int(agg["spam_count"]) if agg else 0
        ham_count = int(agg["ham_count"]) if agg else 0
        avg_conf = round(float(agg["avg_confidence"]), 2) if total else 0.0
        spam_pct = round((spam_count / total) * 100.0, 2) if total else 0.0
        ham_pct = round((ham_count / total) * 100.0, 2) if total else 0.0

        return {
            "total_analyzed": total,
            "spam_count": spam_count,
            "ham_count": ham_count,
            "spam_percentage": spam_pct,
            "ham_percentage": ham_pct,
            "average_confidence": avg_conf,
            "distribution": [
                {"name": "Ham", "count": ham_count, "percentage": ham_pct},
                {"name": "Spam", "count": spam_count, "percentage": spam_pct},
            ],
            "recent_activity": [self._row_to_record(r) for r in recent_rows],
        }

    def clear_records(self) -> int:
        """Delete all stored prediction history records and return deleted row count."""
        try:
            with self._lock, closing(self._connect()) as conn:
                cursor = conn.execute("DELETE FROM email_analyses;")
                deleted = int(cursor.rowcount)
                conn.commit()
            return deleted
        except sqlite3.Error:
            logger.exception("Failed to clear SQLite analysis history.")
            raise
