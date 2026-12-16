"""Check packaging against independently saved notebook-run evidence."""
import json
from pathlib import Path

import pytest
import yaml

from erp_rag.baseline import build_pipeline

ROOT = Path(__file__).resolve().parents[1]


def test_packaging_preserves_golden_set_and_family_results():
    if not (ROOT / "data/processed/northwind_docs.parquet").exists():
        pytest.skip("Requires local Task 04 data; run document extraction first.")
    reference = json.loads((ROOT / "reports/baseline-results.json").read_text())
    pipeline = build_pipeline(yaml.safe_load((ROOT / "config/config.yaml").read_text()), ROOT / "data")
    assert len(pipeline.docs) == reference["documents"]
    assert pipeline.golden_fingerprint() == reference["golden_sha256"]
    retriever = pipeline.retrievers["BM25 + id/month filter + type routing"]
    scores = pipeline.grounded(retriever)
    for row in reference["grounded_scores"]:
        assert scores.loc[row["family"], "grounded exact match"] == pytest.approx(row["grounded exact match"], abs=1e-12)
    # A known date-wording limitation must stay visible after packaging.
    questions = pipeline.gold[pipeline.gold.family == "paraphrase"].copy()
    questions["question"] = questions.question.map(pipeline.reword_date)
    measured = pipeline.score(retriever, questions)
    expected = next(row for row in reference["reworded_scores"] if row["paraphrase questions"] == "date written as '12 June 2017'")
    # One of the 40 reworded questions (31 July 2017) has its top two documents tied at
    # 532.9388; numpy orders that tie differently on Apple ARM (0.175) and Linux x86 (0.200,
    # the notebook's value). Allow exactly one question either way.
    assert measured.loc["paraphrase", "recall@1"] == pytest.approx(expected["recall@1"], abs=1 / 40 + 1e-9)
