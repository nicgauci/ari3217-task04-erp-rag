"""Entry 2: what does a stale index do with questions about documents it does not hold yet?

Scores the frozen 2018 holdout on the version-1 index (documents through
2017-12-31 only). None of these questions can be answered correctly, so the
honest outcome is a refusal. Writes reports/stale-index-check.json.
"""
import json
import sys
import tempfile
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from erp_rag import evaluation as ev  # noqa: E402
from erp_rag.baseline import build_pipeline  # noqa: E402

GIVEN = "BM25 + id/month filter + type routing"


def main():
    settings = yaml.safe_load((ROOT / "config/config.yaml").read_text())
    full = build_pipeline(settings, ROOT / "data")
    dates = ev.availability(full)
    holdout = ev.load_questions(ROOT / settings["holdout"]["path"])
    keep = full.docs[full.docs.doc_id.map(dates) <= pd.Timestamp("2017-12-31")]
    with tempfile.TemporaryDirectory() as work:
        (Path(work) / "processed").mkdir()
        keep.to_parquet(Path(work) / "processed/northwind_docs.parquet")
        stale = build_pipeline(settings, work)
        records = ev.score_questions(stale, holdout, GIVEN)
    out = {"index_through": "2017-12-31", "indexed_documents": int(len(keep)), "questions": int(len(records)), "per_family": {}}
    for family, g in records.groupby("family"):
        answered = g[g.refused == 0]
        out["per_family"][family] = {"n": int(len(g)), "refused": int(g.refused.sum()), "answered": int(len(answered)),
                                     "answered_and_exact_match_by_chance": int(answered["exact match"].sum()),
                                     "grounded_correct": int(g["grounded exact match"].sum())}
    out["answered_share"] = float((records.refused == 0).mean())
    (ROOT / "reports/stale-index-check.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
