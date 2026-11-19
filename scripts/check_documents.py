"""First learning command: read documents through the extracted package."""
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from erp_rag import extract
from erp_rag.checks import check_invoice_totals


def main():
    settings = yaml.safe_load((ROOT / "config/config.yaml").read_text())
    extract.configure(ROOT / "data", settings["kaggle_handle"])
    cached = (ROOT / "data/processed/northwind_docs.parquet").exists()
    started = time.perf_counter()
    documents = extract.extract_all()
    checked = check_invoice_totals(documents)
    print(documents.doc_type.value_counts().to_string())
    print(f"Total documents: {len(documents)}")
    print(f"Invoices passing the decimal-total format check: {checked}")
    print(f"Used existing extracted-text cache: {cached}")
    print(f"Document loading/extraction seconds: {time.perf_counter() - started:.3f}")
    print("This command checks document loading; it does not train or serve the model.")


if __name__ == "__main__":
    main()
