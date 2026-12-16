"""Input safeguards around the unchanged notebook baseline."""
import re


def require_invoice_total(text, document_id):
    """Require one complete decimal total in the task's invoice template.

    This validates format, not arithmetic or agreement with another document.
    Reject rather than guessing when decimal punctuation has been lost.
    """
    lines = re.findall(r"^TotalPrice[^\S\n]+([^\n]*)$", text, re.MULTILINE)
    if len(lines) != 1 or not re.fullmatch(r"[0-9]+\.[0-9]+", lines[0].strip()):
        raise ValueError(
            f"{document_id}: expected exactly one 'TotalPrice' line with a decimal "
            "amount (for example 440.0). Re-extract the original PDF; "
            "do not use damaged CSV text."
        )
    return lines[0].strip()


def check_invoice_totals(documents):
    invoices = documents.loc[documents.doc_type == "invoice"]
    if invoices.empty:
        raise ValueError("No invoices found: cannot validate invoice totals.")
    for row in invoices.itertuples():
        require_invoice_total(row.text, row.doc_id)
    return len(invoices)
