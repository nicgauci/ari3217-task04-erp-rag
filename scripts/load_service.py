"""Controlled peak scenario: four staff, each making one request per second.

Synthetic workload, not observed customer traffic. Client latency includes HTTP
and durable server logging. Run inside Ubuntu to avoid conflating SSH tunnel cost.
"""
import argparse
import concurrent.futures
import json
import math
import random
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def get_stats(base):
    with urllib.request.urlopen(base + "/stats", timeout=30) as response:
        return json.load(response)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://127.0.0.1:8890")
    args = parser.parse_args()
    workload = json.loads((ROOT / "reports/load-questions.json").read_text())
    before = get_stats(args.base)
    def worker(questions):
        rows = []
        for item in questions:
            start = time.perf_counter()
            try:
                request = urllib.request.Request(args.base + "/ask", data=json.dumps({"question": item["question"], "field": item.get("field")}).encode(), headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(request, timeout=30) as response:
                    result = json.load(response)
                    status = response.status
                rows.append({"family": item["family"], "latency_ms": (time.perf_counter() - start) * 1000,
                             "status": status, "refused": result["refused"],
                             "prediction_id": result["prediction_id"], "model_version": result["model_version"]})
            except Exception as error:
                rows.append({"family": item["family"], "latency_ms": (time.perf_counter()-start)*1000, "error": str(error)})
            # Include thinking time in offered load, never in measured latency.
            time.sleep(max(0, 1 - (time.perf_counter() - start)))
        return rows
    random.Random(3217).shuffle(workload)
    started = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        batches = list(pool.map(worker, [workload[i::4] for i in range(4)]))
    elapsed = time.perf_counter() - started
    rows = [row for batch in batches for row in batch]
    after = get_stats(args.base)
    latencies = sorted(row["latency_ms"] for row in rows if "error" not in row)
    report = {"scenario": "Four simulated staff, one request per staff member per second, 240 total requests; synthetic peak scenario, not observed real traffic.",
              "requests": len(rows), "successful_http": len(latencies), "errors": len(rows)-len(latencies),
              "p95_end_to_end_ms": latencies[math.ceil(.95*len(latencies))-1] if latencies else None,
              "duration_seconds": elapsed, "achieved_requests_per_second": len(rows)/elapsed,
              "database_rows_before": before["stored_predictions"], "database_rows_after": after["stored_predictions"],
              "persisted_row_delta": after["stored_predictions"]-before["stored_predictions"],
              "all_successes_have_unique_prediction_ids": len({r["prediction_id"] for r in rows if "error" not in r})==len(latencies),
              "model_versions": sorted({r["model_version"] for r in rows if "error" not in r}),
              "client_location": "Ubuntu host, loopback connection to Docker-published service port",
              "results": rows}
    (ROOT / "reports/load-results.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps({key:value for key,value in report.items() if key != "results"}, indent=2))
    if report["errors"] or report["persisted_row_delta"] != report["successful_http"]:
        raise RuntimeError("Load errors or audit-row mismatch; inspect report before claiming success.")


if __name__ == "__main__":
    main()
