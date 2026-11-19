import pytest

from erp_rag.checks import require_invoice_total


def test_original_pdf_amount_is_preserved():
    text = "Invoice\nOrder ID: 10248\nTotalPrice 440.0\nPage 1"
    assert require_invoice_total(text, "invoice_10248") == "440.0"


@pytest.mark.parametrize("text", [
    "Invoice\nTotalPrice 440 0\nPage 1",  # lost decimal punctuation
    "invoice order id 10248 totalprice 440 0 page 1",  # lossy CSV shape
    "Invoice\nTotalPrice 440.0 extra\nPage 1",  # partial numeric match is unsafe
    "Invoice\nTotalPrice 440.0\nTotalPrice 500.0",  # ambiguous amount
    "Invoice\nOrder ID: 10248\nPage 1",  # absent amount
])
def test_damaged_or_ambiguous_amount_fails_loudly(text):
    with pytest.raises(ValueError, match="invoice_10248.*Re-extract"):
        require_invoice_total(text, "invoice_10248")
