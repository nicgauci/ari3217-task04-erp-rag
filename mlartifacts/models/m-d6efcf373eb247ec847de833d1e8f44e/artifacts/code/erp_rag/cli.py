"""Build and evaluate the packaged baseline using the existing local dataset."""
import argparse
import hashlib
import json
import os
import platform
import time
from importlib.metadata import version
from pathlib import Path

import yaml

from .baseline import build_pipeline


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build and evaluate the given Task 04 baseline.")
    parser.add_argument("--project", type=Path, default=Path.cwd(), help="Project directory containing config/ and data/.")
    parser.add_argument("--data", type=Path, help="Dataset directory; defaults to ERP_DATA or the project's data folder.")
    args = parser.parse_args(argv)
    ROOT = args.project.resolve()
    data_dir = args.data or Path(os.environ.get("ERP_DATA", str(ROOT / "data")))
    if not (ROOT / "config/config.yaml").is_file():
        parser.error(f"No config/config.yaml in {ROOT}. Use --project to select the Task 04 directory.")
    settings = yaml.safe_load((ROOT / "config/config.yaml").read_text())
    cached = (data_dir / "processed/northwind_docs.parquet").exists()
    started = time.perf_counter()
    pipeline = build_pipeline(settings, data_dir)
    best = pipeline.retrievers["BM25 + id/month filter + type routing"]
    retrieval = pipeline.score(best)
    answers = pipeline.grounded(best)
    paraphrases = pipeline.gold[pipeline.gold.family == "paraphrase"].copy()
    paraphrases["question"] = paraphrases.question.map(pipeline.reword_date)
    reworded = pipeline.score(best, paraphrases)
    results = {
        "settings": settings,
        "documents": int(len(pipeline.docs)),
        "golden_questions": int(len(pipeline.gold)),
        "golden_sha256": pipeline.golden_fingerprint(),
        "retrieval": retrieval.to_dict(orient="index"),
        "answers": answers.to_dict(orient="index"),
        "written_out_dates": reworded.to_dict(orient="index"),
        "classifier_training_seconds": pipeline.classifier_training_seconds,
        "index_build_seconds": pipeline.index_build_seconds,
        "build_seconds_excluding_document_loading": pipeline.build_seconds,
        "command_seconds_including_evaluation": time.perf_counter() - started,
        "used_extraction_cache": cached,
        "python": platform.python_version(),
        "packages": {name: version(name) for name in ["numpy", "pandas", "scikit-learn", "rank-bm25", "pdfplumber"]},
        "baseline_source_sha256": hashlib.sha256(Path(__file__).with_name("baseline.py").read_bytes()).hexdigest(),
        "limitations": ["Local run, not a fresh-install/container check.",
                        "Classifier uses given random split, not temporal evaluation.",
                        "Golden relevant-document labels retain baseline ambiguities."],
    }
    target = ROOT / "reports/packaged-baseline-results.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(results, indent=2) + "\n")
    print("\nCORRECT ANSWER WITH RELEVANT SOURCE")
    for family, row in answers.iterrows():
        print(f"{family}: {row['grounded exact match']:.1%}")
    print(f"Golden set: {len(pipeline.gold)} questions; SHA-256 {pipeline.golden_fingerprint()}")
    print(f"Classifier training: {pipeline.classifier_training_seconds:.3f} seconds")
    print(f"Search index building: {pipeline.index_build_seconds:.3f} seconds")
    print(f"Written-out-date first-result score: {reworded.loc['paraphrase', 'recall@1']:.1%}")
    print(f"Saved report: {target}")
    print("This is a local build and evaluation, not a service-latency measurement.")


if __name__ == "__main__":
    main()
