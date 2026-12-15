"""Freeze the forward-in-time holdout (Entry 2, task 1).

Writes holdout/holdout-2018.json and records its start date, size and SHA-256,
plus the SHA-256 of the extracted documents, in config/config.yaml. Run once;
re-running on unchanged data must reproduce the same fingerprints.
"""
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from erp_rag import evaluation as ev  # noqa: E402
from erp_rag.baseline import build_pipeline  # noqa: E402

START = "2018-01-01"
PATH = "holdout/holdout-2018.json"


def main():
    config_path = ROOT / "config/config.yaml"
    settings = yaml.safe_load(config_path.read_text())
    full = build_pipeline(settings, ROOT / "data")
    universe, ambiguous = ev.question_universe(full)
    holdout = universe[universe.available_on >= START].reset_index(drop=True)
    (ROOT / PATH).parent.mkdir(exist_ok=True)
    ev.save_questions(holdout, ROOT / PATH)
    reloaded = ev.load_questions(ROOT / PATH)
    block = {
        "start": START,
        "end": str(holdout.available_on.max().date()),
        "path": PATH,
        "questions": int(len(holdout)),
        "per_family": {k: int(v) for k, v in holdout.family.value_counts().sort_index().items()},
        "sha256": ev.fingerprint(reloaded),
        "ambiguous_paraphrases_dropped": int(ambiguous),
        "data_sha256": ev.data_fingerprint(full.docs),
        "documents": int(len(full.docs)),
    }
    text = config_path.read_text().split("\n# --- Entry 2")[0].rstrip() + "\n"
    text += "\n# --- Entry 2: frozen forward-in-time holdout (written by scripts/freeze_holdout.py)\n"
    text += yaml.safe_dump({"holdout": block}, sort_keys=False)
    config_path.write_text(text)
    print(yaml.safe_dump(block, sort_keys=False))


if __name__ == "__main__":
    main()
