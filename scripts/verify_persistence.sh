#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
curl -fsS http://127.0.0.1:8890/stats > reports/persistence-before.json
docker restart ari3217-task04
ready=false
for attempt in $(seq 1 30); do
  if curl -fsS http://127.0.0.1:8890/stats > reports/persistence-after.json; then
    ready=true
    break
  fi
  sleep 2
done
[ "$ready" = true ]
python3 - <<'PY'
import json
from pathlib import Path
r=Path('reports')
before=json.loads((r/'persistence-before.json').read_text())
after=json.loads((r/'persistence-after.json').read_text())
assert before['stored_predictions']>=4
assert after['stored_predictions']==before['stored_predictions']
assert after['model_version']==before['model_version']
assert after['handler_sample_count']==0
report={'passed':True,'stored_predictions_before':before['stored_predictions'],
        'stored_predictions_after':after['stored_predictions'],
        'model_version':after['model_version'],
        'scope':'Same container restarted with SQLite database in the mounted reports directory. Process metrics reset; audit rows persist.'}
(r/'persistence-check.json').write_text(json.dumps(report,indent=2)+'\n')
print('Prediction records survived container restart.')
PY
