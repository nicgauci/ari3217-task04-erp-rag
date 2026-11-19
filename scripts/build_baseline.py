"""Compatibility wrapper; installed users can use erp-build instead."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from erp_rag.cli import main
if __name__ == "__main__":
    main(["--project", str(ROOT)])
