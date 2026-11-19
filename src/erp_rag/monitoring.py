"""Durable per-prediction records and process-local Prometheus measurements."""
import math
import sqlite3
import threading
from collections import deque
from contextlib import contextmanager
from pathlib import Path

from prometheus_client import CollectorRegistry, Counter, Histogram


class Monitor:
    def __init__(self, database):
        self.database = Path(database)
        self.database.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as connection:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute("""CREATE TABLE IF NOT EXISTS predictions (
                prediction_id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
                question TEXT NOT NULL, answer TEXT, citation TEXT,
                refused INTEGER NOT NULL, reason TEXT, model_version TEXT NOT NULL,
                question_chars INTEGER NOT NULL, compute_ms REAL NOT NULL
            )""")
        self.registry = CollectorRegistry()
        self.requests = Counter("erp_requests", "Completed /ask requests", ["outcome"], registry=self.registry)
        self.latency = Histogram("erp_request_latency_seconds", "Handler time including durable logging, excluding HTTP serialization", buckets=(.001, .005, .01, .025, .05, .1, .25, .5, 1, 2, 5), registry=self.registry)
        self.input_chars = Histogram("erp_question_chars", "Input feature: question length in characters", buckets=(20, 40, 60, 80, 120, 200, 500, 1000, 2000), registry=self.registry)
        self.timings = deque(maxlen=10000)
        self.lock = threading.Lock()

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.database, timeout=30)
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def record(self, prediction_id, question, result, model_version, compute_ms):
        # Commit before returning an answer. A database failure fails the
        # request rather than returning a prediction with no audit record.
        with self.connect() as connection:
            connection.execute("""INSERT INTO predictions
                (prediction_id, question, answer, citation, refused, reason,
                 model_version, question_chars, compute_ms)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (prediction_id, question, result["answer"], result["citation"],
                 int(result["refused"]), result["reason"], model_version,
                 len(question), compute_ms))

    def observe(self, seconds, question, outcome):
        self.requests.labels(outcome=outcome).inc()
        self.latency.observe(seconds)
        self.input_chars.observe(len(question))
        with self.lock:
            self.timings.append(seconds)

    def snapshot(self):
        with self.connect() as connection:
            count, refusals, chars = connection.execute(
                "SELECT COUNT(*), COALESCE(SUM(refused),0), COALESCE(AVG(question_chars),0) FROM predictions"
            ).fetchone()
            versions = connection.execute("SELECT COUNT(DISTINCT model_version) FROM predictions").fetchone()[0]
        with self.lock:
            timings = sorted(self.timings)
        p95 = timings[math.ceil(.95 * len(timings)) - 1] * 1000 if timings else None
        return {"stored_predictions": count, "stored_refusals": refusals,
                "mean_question_chars": chars, "stored_model_versions": versions,
                "handler_p95_ms": p95, "handler_sample_count": len(timings),
                "latency_scope": "Last 10,000 handler completions since process start; includes logging, excludes network/serialization."}
