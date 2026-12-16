"""CI gate: score the configured retriever on the frozen holdout; exit 1 below any floor."""
import argparse
import json
import sys
from pathlib import Path

import yaml

from . import evaluation as ev
from .baseline import build_pipeline


def main(argv=None):
    parser = argparse.ArgumentParser(description="Entry 2 gate on the frozen forward holdout.")
    parser.add_argument("--project", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    root = args.project.resolve()
    settings = yaml.safe_load((root / "config/config.yaml").read_text())
    gate = yaml.safe_load((root / "config/gate.yaml").read_text())
    holdout = ev.load_questions(root / settings["holdout"]["path"])
    if ev.fingerprint(holdout) != settings["holdout"]["sha256"]:
        print("GATE FAILED: holdout file does not match its frozen SHA-256 in config/config.yaml")
        return 1
    full = build_pipeline(settings, root / "data")
    records, _ = ev.forward_scores(settings, full, holdout, gate["retriever"])
    reworded, _ = ev.forward_scores(settings, full, ev.reword_paraphrases(full, holdout), gate["retriever"])
    scores = {**records.groupby("family")[gate["metric"]].mean().to_dict(),
              **reworded.groupby("family")[gate["metric"]].mean().to_dict()}
    failures, rows = [], []
    for family, floor in gate["floors"].items():
        value = float(scores[family])
        ok = value >= floor
        rows.append({"family": family, "score": round(value, 4), "floor": floor, "pass": ok})
        print(f"{'PASS' if ok else 'FAIL'}  {family:28s} {gate['metric']} {value:.3f}  floor {floor:.2f}")
        if not ok:
            failures.append(family)
    result = {"retriever": gate["retriever"], "metric": gate["metric"], "holdout_sha256": settings["holdout"]["sha256"],
              "results": rows, "passed": not failures}
    (root / "reports").mkdir(exist_ok=True)
    (root / "reports/gate-result.json").write_text(json.dumps(result, indent=1) + "\n")
    if failures:
        print(f"GATE FAILED on: {', '.join(failures)}")
        return 1
    print("GATE PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
