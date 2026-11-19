# Entry 1 service evidence

| Measure | Result | Evidence / scope |
|---|---|---|
| Headline metric: correct answer plus relevant source | ID 100%; paraphrase 90%; stock 100% | Original 200-question golden set; ambiguities retained; not a temporal evaluation. |
| Fresh-copy baseline result | Same scores and complete golden fingerprint | Fresh local clone of commit 3e4d946; new pinned Mac environment; raw PDFs re-extracted. This predates service/monitoring additions. |
| Container baseline result | Same scores and fingerprint | Monitored Linux ARM64 container, source 8f7127c; shared extraction and baseline code. |
| Classifier training time in monitored container | 0.738 s | Separate from data loading, index building and request latency. |
| Search-index building time | 0.257 s | Same measured container build run. |
| Docker-reported image size | 236,482,369 bytes (236.5 MB) | Docker image inspect; architecture arm64; image ID in monitoring-summary.json. |
| Online p95 response time | 41.6 ms | Ubuntu-host HTTP client to Docker, includes network and durable logging; warm service, excludes cold start and SSH tunnel. |
| Load scenario | 240 requests, four clients, one request/client/second | Declared synthetic staff peak; 200 golden, 10 date variants, 30 refusal cases. Duration 60.2 s; achieved 3.99 requests/s. |
| HTTP errors / persisted predictions during load | 0 / 240 | Every successful HTTP response had a unique prediction ID and a matching added audit row. HTTP success includes intentional refusals; it is not answer accuracy. |
| Persistence across restart | 4 rows before and after | Same container restarted; mounted SQLite database preserved records; process metrics reset. |

Dashboard panel: `dashboard-panel.png`, an export of measured values, not a browser
screenshot. The live dashboard was visually checked in Safari. Its server-handler
p95 excludes network and differs from the end-to-end p95 above. JSON/text reports
retain raw measurements, image metadata and per-request latency records.
