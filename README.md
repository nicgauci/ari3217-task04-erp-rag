# ARI3217 Task 04 — setup workspace

Prepared 6 November 2026; packaging work started 19 November. This is an assessment in progress.

## Current package commands

From this project folder, using the existing Mac environment:

```sh
.venv/bin/python -m pip install --no-deps --no-build-isolation .
.venv/bin/erp-build
.venv/bin/python -m pytest tests -q
```

The install command assumes the pinned dependencies and build tools are already
installed. It is not a fresh-environment installation recipe. Standard installation
copies the source into the environment: reinstall after editing package code.
The older `scripts/build_baseline.py` command remains available as a wrapper.
Use `erp-build --project /path/to/ARI3217-Task04` from another directory.

The command saves `reports/packaged-baseline-results.json`. It records family
scores, the golden fingerprint and separate classifier-training/index-building
times. It uses cached extracted text when available. It does not serve requests.
Seven tests check malformed totals and agreement with saved notebook results.
The local activation script has been corrected to quote this folder's spaces.
The thin-client notebook is `notebooks/04_erp_document_rag.client.ipynb`: select
the Task 04 venv kernel and run its three code cells from the top. It imports the
installed package, displays family scores and runs one invoice-total example.
## Entry 2: honest holdout, CI gate, registry and monitoring

```sh
make data      # download (Kaggle, Apache-2.0) and extract the PDFs once
make ci        # lint -> tests -> data validation -> gate, in that order (also run by GitHub Actions)
make track     # MLflow runs + registry (sqlite:///mlflow.db, artifacts in mlartifacts/)
make drift     # monthly drift-vs-metric backtest and figure
.venv/bin/mlflow ui --backend-store-uri sqlite:///mlflow.db   # browse runs and the registry
```

- Holdout: `holdout/holdout-2018.json`, 1,343 questions from 2018-01-01; start date and
  SHA-256 in `config/config.yaml` (ADR-0001).
- Gate: grounded exact match per family, floors in `config/gate.yaml` (ADR-0002).
- Registry: `erp-doc-assistant`, `champion` alias, rollback history in
  `reports/registry-history.json`; policy in ADR-0003. Model card: `docs/model-card.md`.
- Drift: `reports/figures/drift-vs-metric.png`, `reports/drift-summary.json`.
- `PYTHONPATH=src` is set by the Makefile: on this Mac the editable-install `.pth` file is
  flagged hidden, which Python 3.13 skips.

## Entry 3: knowledge layer

```sh
make kg        # SHACL shapes, graph/index sync, competency questions, release fingerprint (part of make ci)
make compare   # baseline, graph and no-graph control on the frozen holdout, logged to MLflow
.venv/bin/python scripts/restore_knowledge.py kg-v1.0   # rollback drill on a temporary copy
```

Edit only `kg/reference.ttl`; orders and reports are regenerated from the documents. Releases:
tags `kg-v1.0` and `kg-v1.1`, fingerprint in `kg/release.json`. Decision: ADR-0004.

## Fresh-copy check

`scripts/reproduce.py` clones the local committed repository into a temporary
folder, creates an isolated Python environment, installs
`requirements-reproduce-macos-py313.txt`, installs the package, re-extracts the
shared raw PDFs without copying the text cache, runs `erp-build` and the tests,
then compares the golden hash and grounded family scores with saved reference
results. It requires network access to download dependencies. Run with:

```sh
.venv/bin/python scripts/reproduce.py
```

The successful check is recorded in `reports/reproduction-results.json` and
`reports/reproduction.log`, with the source commit. Its scope is a fresh local
clone/environment on the same Mac and interpreter version, using the same raw
dataset; it does not establish container or Linux compatibility.
## Verified container

Ubuntu project: `/home/student/ari3217/task04-entry1-4b8e4f4`.
Image: `ari3217-task04:entry1`; container: `ari3217-task04`.
The service listens on Ubuntu loopback port 8890; an authenticated localhost-only
SSH tunnel currently exposes it on the Mac at http://127.0.0.1:8890/docs.
The tunnel depends on the current SSH connection and is not permanent hosting.

The container reproduced the baseline scores and passed four real HTTP checks.
Docker reported an image size of 236,312,414 bytes (about 236 MB), ARM64.
Exact source commit, image identifier and scope are in
`reports/container-summary.json`. The service and build command use the same
pipeline and configured data directory. The first attempt's data-path mismatch
and corrected run are retained in the build logs.
## Monitoring and controlled load

The current container logs completed answers/refusals to SQLite in the mounted
reports directory, with prediction IDs, model versions, question lengths and
source citations. `/metrics` exposes Prometheus request, handler-latency and input
length measurements. `/dashboard` displays live values; `/stats` provides JSON.
The same SSH tunnel exposes http://127.0.0.1:8890/dashboard on the Mac.

Controlled scenario: four simulated staff, one question each per second, 240
requests. All 240 HTTP requests completed and added 240 audit records; zero HTTP
errors. End-to-end p95 was 41.6 ms from Ubuntu host to Docker, excluding tunnel and
cold start. This is synthetic peak traffic, not observed business usage or proof
of correct answers. Four records survived an explicit restart. Process metrics
reset while the mounted database persists. VM clock synchronization was not
established; duration measurements use a monotonic clock.

See `reports/service-evidence.md`, `reports/load-results.json`,
`reports/persistence-check.json` and `reports/dashboard-panel.png` (exported
measurements, not a browser screenshot). The monitored image details supersede
the initial container image size above. Thirteen local tests pass.
The original instructions below describe the initial setup state.

## Start on this Mac

Open this folder in VS Code. Select `.venv/bin/python` as the Python interpreter and notebook kernel.

```sh
source .venv/bin/activate
export DATASETS_TASKS_DATA="$PWD/data"
export KAGGLEHUB_CACHE="$PWD/data/kaggle-cache"
```

Open `notebooks/04_erp_document_rag.original.ipynb`. Restart the kernel and run from the top. Preserve this original and use a separate working notebook when refactoring.

The environment uses the existing Anaconda Python 3.13.5 interpreter, isolated with venv, on arm64. The notebook requires Python >=3.11. macOS system Python 3.9.6 is too old. Exact installed versions are in `requirements-macos-py313.txt`; do not blindly reuse a Mac environment freeze in Linux. The course examples use Python 3.12, so select a consistent Linux/container interpreter and regenerate and validate a Linux lock there.

## Data

Source: https://www.kaggle.com/datasets/ayoubcherguelaine/company-documents-dataset
Licence stated by the task card: Apache-2.0. Synthetic Northwind documents, not real customer records. Public version 1 downloaded using kagglehub without sign-in. Data are excluded from Git. `data/raw/northwind/` links to the downloaded Kaggle cache; keep both together. The notebook re-extracts PDFs; the shipped CSV is used only for the lecturer's lossy-extraction comparison, never as the production document source.

## What is and is not implemented

Baseline and service libraries installed and pinned; configuration values transcribed; empty folders prepared for the required layout. `src/erp_rag`, tests, API, Dockerfile and monitoring remain assessment work. No GitHub repository was published, no VLE content changed, and no coursework submitted.

Source notebook: https://github.com/ARI3217/Project2026-27/blob/main/04_erp_document_rag.ipynb
Repository inspected at commit ca5136b877ca65a9508198f2e63d953c3dc4d15f.

Read `../ARI3217-catch-up.md` for the course chronology, assessment requirements, setup checklist and unresolved issues.

## Setup check result

The original baseline code cells complete. Main routed metrics and golden-set hash match. Written-out-date retrieval differs (recall@1 0.175 vs reference prose 0.20; recall@5 0.575 vs 0.62). See reports and catch-up guide; this difference needs investigation before final baseline/gate claims. Cached execution is ~7.42s, excluding download/extraction.


## Entry 1 draft and recording material

The reviewed diary PDF and editable Word draft, slide PDF and PowerPoint,
recording guide and final checklist are in `output/entry-1/`. Read the reflection
and review assumptions before recording and submission; these files are drafts,
not a submitted assessment.

The additional retrieval chronology replay is in
`reports/forward-time-results.json` (script `scripts/evaluate_forward_time.py`).
It evaluated 55 questions in monthly snapshots: ID 34/34, paraphrase 10/12, stock
9/9. Availability dates were inferred and selection was retrospective. It does
not replace the supplied classifier's random split or establish prospective
holdout performance.
