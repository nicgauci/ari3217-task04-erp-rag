import sqlite3

import pytest

from erp_rag.monitoring import Monitor


def test_predictions_survive_monitor_restart_with_version_and_input(tmp_path):
    path = tmp_path / "predictions.sqlite3"
    first = Monitor(path)
    first.record("request-a", "Invoice total?", {"answer": "440.0", "citation": "invoice_10248", "refused": False, "reason": None}, "model-a", 2.5)
    first.record("request-b", "Missing product?", {"answer": None, "citation": None, "refused": True, "reason": "Unknown"}, "model-a", 1)
    reopened = Monitor(path)
    assert reopened.snapshot()["stored_predictions"] == 2
    assert reopened.snapshot()["stored_refusals"] == 1
    with reopened.connect() as connection:
        row = connection.execute("SELECT model_version, question_chars, answer, citation FROM predictions WHERE prediction_id='request-a'").fetchone()
    assert row == ("model-a", len("Invoice total?"), "440.0", "invoice_10248")
    assert reopened.snapshot()["handler_sample_count"] == 0  # metrics reset; database does not


def test_duplicate_request_identifier_cannot_silently_replace_audit(tmp_path):
    monitor = Monitor(tmp_path / "predictions.sqlite3")
    result = {"answer": "440.0", "citation": "invoice_10248", "refused": False, "reason": None}
    monitor.record("same", "Original question", result, "model-a", 1)
    with pytest.raises(sqlite3.IntegrityError):
        monitor.record("same", "Changed question", result, "model-b", 1)
    assert monitor.snapshot()["stored_predictions"] == 1
