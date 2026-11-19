"""Verify real HTTP responses and record container baseline agreement."""
import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    cases = [
        ("What was the total price of order 10973?", "291.55", "invoice_10973", False),
        ("How many units of Alice Mutton were in stock in 2016-12?", None, None, True),
        ("How many orders did Speedy Express deliver to USA in 2017?", None, None, True),
        ("What was the discount on order 10248?", None, None, True),
    ]
    responses = []
    for question, answer, citation, refused in cases:
        request = urllib.request.Request(
            "http://127.0.0.1:8890/ask",
            data=json.dumps({"question": question}).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.load(response)
        assert (result["answer"], result["citation"], result["refused"]) == (answer, citation, refused), result
        assert result["model_version"]
        responses.append({"question": question, "response": result})
    baseline = json.loads((ROOT / "reports/packaged-baseline-results.json").read_text())
    expected = json.loads((ROOT / "reports/baseline-results.json").read_text())
    assert baseline["golden_sha256"] == expected["golden_sha256"]
    for row in expected["grounded_scores"]:
        assert baseline["answers"][row["family"]]["grounded exact match"] == row["grounded exact match"]
    report = {"http_checks_passed": len(responses), "responses": responses,
              "golden_sha256": baseline["golden_sha256"],
              "grounded_scores": baseline["answers"],
              "preprocessing": "The service and build command both call the same build_pipeline function and PDF extraction code.",
              "limitation": "These are correctness smoke checks, not realistic-load performance measurements."}
    (ROOT / "reports/container-checks.json").write_text(json.dumps(report, indent=2) + "\n")
    print("Four HTTP checks passed; container baseline scores and golden hash match.")


if __name__ == "__main__":
    main()
