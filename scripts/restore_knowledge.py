"""Entry 3 rollback drill: take kg/ from a release tag, rebuild the graph, check its fingerprint.

Works on a temporary copy, so the working tree is not touched. To roll back for real:
    git checkout kg-v1.0 -- kg/ && make kg
"""
import io
import json
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from erp_rag import knowledge as kn


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else "kg-v1.0"
    current = json.loads((ROOT / "kg/release.json").read_text())
    with tempfile.TemporaryDirectory(prefix="ari3217-restore-") as work:
        archive = subprocess.check_output(["git", "-C", str(ROOT), "archive", tag, "kg"])
        tarfile.open(fileobj=io.BytesIO(archive)).extractall(work, filter="data")
        recorded = json.loads((Path(work) / "kg/release.json").read_text())
        status = kn.main(["--project", str(ROOT), "--kg", str(Path(work) / "kg")])
    commit = subprocess.check_output(["git", "-C", str(ROOT), "rev-list", "-n1", tag], text=True).strip()
    result = {"from_release": current["version"], "from_sha256": current["graph_sha256"], "restored_tag": tag, "tag_commit": commit,
              "recorded_sha256": recorded["graph_sha256"], "rebuilt_matches": status == 0}
    (ROOT / "reports/kg-rollback.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps(result, indent=1))
    return status


if __name__ == "__main__":
    sys.exit(main())
