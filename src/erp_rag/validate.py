"""CI data validation: schemas on the parsed tables, document counts and frozen fingerprints."""
import argparse
import sys
from pathlib import Path

import pandera.pandas as pa
import yaml

from . import evaluation as ev
from .baseline import build_pipeline

ORDER_ID = pa.Column(int, pa.Check.in_range(10248, 11077), unique=True)
DATE = pa.Column(str, pa.Check.str_matches(r"^\d{4}-\d{2}-\d{2}$"))
INVOICES = pa.DataFrameSchema({"order_id": ORDER_ID, "order_date": DATE, "customer_id": pa.Column(str),
                               "contact": pa.Column(str), "total": pa.Column(float, pa.Check.gt(0))})
SHIPPING = pa.DataFrameSchema({"order_id": ORDER_ID, "order_date": DATE, "shipped_date": DATE,
                               "shipper": pa.Column(str, pa.Check.isin(["Federal Shipping", "Speedy Express", "United Package"])),
                               "total": pa.Column(float, pa.Check.gt(0))})
STOCK = pa.DataFrameSchema({"month": pa.Column(str, pa.Check.str_matches(r"^20\d{2}-\d{2}$")),
                            "report": pa.Column(str, pa.Check.isin(["monthly", "category"])),
                            "units_sold": pa.Column(int, pa.Check.ge(0)), "units_in_stock": pa.Column(int, pa.Check.ge(0)),
                            "unit_price": pa.Column(float, pa.Check.gt(0))})
EXPECTED_DOCS = {"invoice": 830, "purchase_order": 830, "shipping_order": 809, "stock_report": 207}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Validate Task 04 data against its contract and frozen fingerprints.")
    parser.add_argument("--project", type=Path, default=Path.cwd())
    root = parser.parse_args(argv).project.resolve()
    settings = yaml.safe_load((root / "config/config.yaml").read_text())
    frozen = settings["holdout"]
    problems = []
    full = build_pipeline(settings, root / "data")  # also checks invoice totals and cross-document agreement
    counts = full.docs.doc_type.value_counts().to_dict()
    if counts != EXPECTED_DOCS:
        problems.append(f"document counts {counts} != {EXPECTED_DOCS}")
    for name, schema, table in [("invoices", INVOICES, full.invoices), ("shipping", SHIPPING, full.shipping), ("stock", STOCK, full.stock)]:
        try:
            schema.validate(table, lazy=True)
            print(f"ok    schema {name}: {len(table)} rows")
        except pa.errors.SchemaErrors as err:
            problems.append(f"schema {name}: {len(err.failure_cases)} failing values")
    if ev.data_fingerprint(full.docs) != frozen["data_sha256"]:
        problems.append("extracted documents differ from the data_sha256 frozen with the holdout")
    holdout = ev.load_questions(root / frozen["path"])
    if ev.fingerprint(holdout) != frozen["sha256"]:
        problems.append("holdout file differs from its frozen sha256")
    if str(holdout.available_on.min().date()) < frozen["start"]:
        problems.append("holdout contains questions dated before its start")
    universe, _ = ev.question_universe(full)
    regenerated = universe[universe.available_on >= frozen["start"]].reset_index(drop=True)
    if ev.fingerprint(regenerated) != frozen["sha256"]:
        problems.append("holdout regenerated from today's data does not match the frozen holdout")
    for problem in problems:
        print("FAIL  " + problem)
    if problems:
        print("DATA VALIDATION FAILED")
        return 1
    print(f"ok    {len(full.docs)} documents, holdout {len(holdout)} questions from {frozen['start']}, fingerprints match")
    print("DATA VALIDATION PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
