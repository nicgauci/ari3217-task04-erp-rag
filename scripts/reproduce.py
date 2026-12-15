"""Fresh local Git clone + isolated environment + raw-PDF baseline reproduction."""
import hashlib
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    started = time.perf_counter()
    destination = Path(tempfile.mkdtemp(prefix="ari3217-reproduction-"))
    clone = destination / "project"
    log_path = ROOT / "reports/reproduction.log"
    summary_path = ROOT / "reports/reproduction-results.json"
    commit = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    result = {"source_commit": commit, "workspace": str(destination), "success": False,
              "scope": "Fresh local clone and venv on this Mac; same interpreter version and shared raw dataset; no extracted-text cache copied."}
    try:
        with log_path.open("w") as log:
            def run(label, arguments):
                print(label, flush=True)
                log.write(f"\n{label}\n")
                log.flush()
                subprocess.run(arguments, cwd=clone if clone.exists() else ROOT,
                               stdout=log, stderr=subprocess.STDOUT, check=True)
            run("Cloning committed project", ["git", "clone", "--local", str(ROOT), str(clone)])
            raw = ROOT / "data/raw"
            (clone / "data").mkdir()
            (clone / "data/raw").symlink_to(raw.resolve(), target_is_directory=True)
            assert not (clone / "data/processed").exists()
            environment = destination / "venv"
            run("Creating isolated Python environment", [sys._base_executable, "-m", "venv", str(environment)])
            python = str(environment / "bin/python")
            run("Installing exact recorded requirements", [python, "-m", "pip", "install", "--disable-pip-version-check", "--no-cache-dir", "--retries", "0", "-r", str(clone / "requirements-reproduce-macos-py313.txt")])
            run("Installing committed package", [python, "-m", "pip", "install", "--no-deps", "--no-build-isolation", str(clone)])
            run("Checking installed dependencies", [python, "-m", "pip", "check"])
            run("Re-extracting raw PDFs and evaluating installed application", [str(environment / "bin/erp-build"), "--project", str(clone)])
            run("Running regression and input tests", [python, "-m", "pytest", str(clone / "tests"), "-q"])
        measured = json.loads((clone / "reports/packaged-baseline-results.json").read_text())
        reference = json.loads((clone / "reports/baseline-results.json").read_text())
        assert measured["golden_sha256"] == reference["golden_sha256"]
        assert measured["used_extraction_cache"] is False
        for row in reference["grounded_scores"]:
            assert measured["answers"][row["family"]]["grounded exact match"] == row["grounded exact match"]
        result.update(success=True, fresh_result=measured,
                      requirements_sha256=hashlib.sha256((clone / "requirements-reproduce-macos-py313.txt").read_bytes()).hexdigest())
        print("Fresh-copy scores and golden fingerprint match.", flush=True)
    except Exception as error:
        result["error"] = str(error)
        raise
    finally:
        result["total_seconds"] = time.perf_counter() - started
        summary_path.write_text(json.dumps(result, indent=2) + "\n")
        print(f"Report: {summary_path}\nDetails: {log_path}", flush=True)


if __name__ == "__main__":
    main()
