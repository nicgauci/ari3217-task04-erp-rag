"""Entry 2: the holdout is frozen, forward scoring never sees the future, and the drift maths is right."""
from pathlib import Path

import pandas as pd
import pytest
import yaml

from erp_rag import evaluation as ev

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = yaml.safe_load((ROOT / "config/config.yaml").read_text())
HAS_DATA = (ROOT / "data/processed/northwind_docs.parquet").exists()


def test_psi_is_zero_for_identical_mix_and_grows_with_shift():
    same = ["a", "b", "b", "c"] * 25
    assert ev.psi(same, same) == pytest.approx(0, abs=1e-9)
    assert ev.psi(same, ["a"] * 90 + ["b"] * 10) > 0.25


def test_bootstrap_interval_contains_mean_and_is_degenerate_for_constants():
    mean, lo, hi = ev.bootstrap([1, 0, 1, 1, 0, 1, 1, 1])
    assert lo <= mean <= hi
    assert ev.bootstrap([1.0] * 50) == (1.0, 1.0, 1.0)


def test_frozen_holdout_matches_config_and_starts_on_cutoff():
    holdout = ev.load_questions(ROOT / SETTINGS["holdout"]["path"])
    assert ev.fingerprint(holdout) == SETTINGS["holdout"]["sha256"]
    assert len(holdout) == SETTINGS["holdout"]["questions"]
    assert holdout.available_on.min() >= pd.Timestamp(SETTINGS["holdout"]["start"])


def test_fingerprint_changes_when_one_answer_changes():
    holdout = ev.load_questions(ROOT / SETTINGS["holdout"]["path"]).head(20)
    edited = holdout.copy()
    edited.loc[0, "answer"] = "tampered"
    assert ev.fingerprint(edited) != ev.fingerprint(holdout)


@pytest.mark.skipif(not HAS_DATA, reason="Requires local Task 04 data; run make data first.")
def test_forward_index_contains_no_document_after_the_questions_month():
    from erp_rag.baseline import build_pipeline

    full = build_pipeline(SETTINGS, ROOT / "data")
    dates = ev.availability(full)
    holdout = ev.load_questions(ROOT / SETTINGS["holdout"]["path"])
    january = holdout[holdout.month == "2018-01"].head(30)
    records, sizes = ev.forward_scores(SETTINGS, full, january, "BM25 + id/month filter + type routing")
    allowed = sum(1 for d in dates.values() if d <= pd.Timestamp("2018-01-31"))
    assert sizes == {"2018-01": allowed} and allowed < len(full.docs)
    assert set(records.citation) <= {k for k, d in dates.items() if d <= pd.Timestamp("2018-01-31")}
