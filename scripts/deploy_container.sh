#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [ "$(id -u)" -ne 0 ]; then
  echo "Run with sudo bash scripts/deploy_container.sh"
  exit 1
fi
task_uid=$(id -u student)
task_gid=$(id -g student)
install -d -o "$task_uid" -g "$task_gid" data/processed reports
docker build --progress plain -t ari3217-task04:entry1 .
docker image inspect ari3217-task04:entry1 > reports/container-image.json
if docker container inspect ari3217-task04 >/dev/null 2>&1; then
  echo "A container named ari3217-task04 already exists; inspect it before replacing it."
  exit 1
fi
docker run -d --name ari3217-task04 \
  --user "$task_uid:$task_gid" \
  -p 127.0.0.1:8890:8000 \
  -v "$PWD/data:/data" \
  -v "$PWD/reports:/app/reports" \
  ari3217-task04:entry1
ready=false
for attempt in $(seq 1 60); do
  if curl -fsS http://127.0.0.1:8890/health > reports/container-health.json; then
    ready=true
    break
  fi
  sleep 2
done
if [ "$ready" != true ]; then
  docker logs ari3217-task04
  exit 1
fi
docker exec ari3217-task04 erp-build --project /app
python3 scripts/check_container.py
python3 scripts/check_monitoring.py
bash scripts/verify_persistence.sh
python3 scripts/load_service.py
docker logs ari3217-task04 > reports/container-startup.log 2>&1
chown "$task_uid:$task_gid" reports/container-*.json reports/container-startup.log
echo "Container build, baseline evaluation and HTTP checks completed."
