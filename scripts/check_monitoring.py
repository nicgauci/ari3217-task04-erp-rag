"""Confirm actual HTTP metrics and persisted rows after correctness requests."""
import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
with urllib.request.urlopen("http://127.0.0.1:8890/stats") as response:
    stats = json.load(response)
with urllib.request.urlopen("http://127.0.0.1:8890/metrics") as response:
    metrics = response.read().decode()
assert stats["stored_predictions"] >= 4
assert stats["stored_refusals"] >= 3
assert "erp_requests_total" in metrics
assert "erp_request_latency_seconds_count" in metrics
assert "erp_question_chars_count" in metrics
(ROOT / "reports/monitoring-checks.json").write_text(json.dumps(stats, indent=2)+"\n")
(ROOT / "reports/metrics-snapshot.txt").write_text(metrics)
print("Persistent prediction records and all three required metrics verified.")
