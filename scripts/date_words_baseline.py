"""Entry 2: does the given pipeline beat plain BM25 once the ISO date is written in words?

Logs one MLflow run per retriever on the date-in-words version of the frozen holdout's
264 paraphrase questions (forward index, no future documents).
"""
import os
import subprocess
import sys
from pathlib import Path

import mlflow
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from erp_rag import evaluation as ev  # noqa: E402
from erp_rag.baseline import build_pipeline  # noqa: E402


def main():
    settings = yaml.safe_load((ROOT / "config/config.yaml").read_text())
    full = build_pipeline(settings, ROOT / "data")
    holdout = ev.load_questions(ROOT / settings["holdout"]["path"])
    reworded = ev.reword_paraphrases(full, holdout)
    store = Path(os.environ.get("ENTRY2_TRACKING_DIR", ROOT))
    mlflow.set_tracking_uri(f"sqlite:///{store / 'mlflow.db'}")
    mlflow.set_experiment("entry2-honest-gate")
    commit = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    for name, retriever in [("date-in-words-given", "BM25 + id/month filter + type routing"),
                            ("date-in-words-bm25-raw", "BM25, raw tokens")]:
        records, _ = ev.forward_scores(settings, full, reworded, retriever)
        mean, lo, hi = ev.bootstrap(records["grounded exact match"])
        with mlflow.start_run(run_name=name) as run:
            mlflow.set_tags({"git_commit": commit, "data_sha256": settings["holdout"]["data_sha256"],
                             "holdout_sha256": settings["holdout"]["sha256"], "split": "forward, paraphrases with date in words"})
            mlflow.log_params({"retriever": retriever, "questions": len(reworded)})
            mlflow.log_metrics({"para_words.gem": mean, "para_words.gem_lo": lo, "para_words.gem_hi": hi})
            print(f"{name}: run {run.info.run_id} grounded {mean:.3f} [{lo:.3f}, {hi:.3f}]")


if __name__ == "__main__":
    main()
