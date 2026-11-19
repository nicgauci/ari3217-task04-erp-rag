"""Check actual baseline answers and explicit refusal boundaries."""
from pathlib import Path

import pytest
import yaml

from erp_rag.baseline import build_pipeline
from erp_rag.service import respond

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def pipeline():
    if not (ROOT / "data/processed/northwind_docs.parquet").exists():
        pytest.skip("Requires local Task 04 data.")
    return build_pipeline(yaml.safe_load((ROOT / "config/config.yaml").read_text()), ROOT / "data")


def test_invoice_answer_preserves_source(pipeline):
    result = respond(pipeline, "What was the total price of order 10973?")
    assert result["answer"] == "291.55"
    assert result["citation"] == "invoice_10973"
    assert not result["refused"]


def test_missing_product_month_is_unknown_not_zero(pipeline):
    result = respond(pipeline, "How many units of Alice Mutton were in stock in 2016-12?")
    assert result["refused"]
    assert result["answer"] is None
    assert result["citation"] is None


def test_aggregate_is_not_answered_from_five_documents(pipeline):
    result = respond(pipeline, "How many orders did Speedy Express deliver to USA in 2017?")
    assert result["refused"]
    assert result["answer"] is None


def test_unsupported_discount_is_not_guessed(pipeline):
    result = respond(pipeline, "What was the discount on order 10248?")
    assert result["refused"]
    assert result["answer"] is None
