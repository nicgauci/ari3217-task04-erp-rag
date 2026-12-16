"""Attach docs/model-card.md to the registered champion version (and log it to its source run)."""
import os
import sys
from pathlib import Path

import mlflow
from mlflow import MlflowClient

ROOT = Path(__file__).resolve().parents[1]
MODEL = "erp-doc-assistant"


def main():
    store = Path(os.environ.get("ENTRY2_TRACKING_DIR", ROOT))
    mlflow.set_tracking_uri(f"sqlite:///{store / 'mlflow.db'}")
    client = MlflowClient()
    card = ROOT / "docs/model-card.md"
    version = client.get_model_version_by_alias(MODEL, "champion")
    with mlflow.start_run(run_id=version.run_id):
        mlflow.log_artifact(str(card), "model_card")
    client.update_model_version(MODEL, version.version, description=card.read_text())
    client.set_model_version_tag(MODEL, version.version, "model_card", "docs/model-card.md")
    print(f"attached model card to {MODEL} v{version.version} (run {version.run_id})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
