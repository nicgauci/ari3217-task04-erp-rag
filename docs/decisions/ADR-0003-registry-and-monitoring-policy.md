# ADR-0003: Champion alias, rollback and monitoring policy

Status: proposed, 15 December 2026 (Entry 2, Session 06)

## Registry

The model is registered in MLflow as `erp-doc-assistant`. A version is three things: the
configuration, the package source and an index window (`index_through`).

| Version | Index window | Notes |
|---|---|---|
| 1 | through 2017-12-31 | Scored forward on the holdout; passed the gate |
| 2 | through 2018-05-31 | Same code, refreshed index |

The champion moves are recorded in `reports/registry-history.json`:

1. `champion` → v1
2. promoted to v2
3. rolled back to v1 as a drill

## Who may move `champion`

- **Promote:** only the model owner (the author). The candidate version needs a passing
  `make ci` run on GitHub Actions for its commit, and a link to that run is added to the
  version description.
- **Roll back:** the engineer on call may point `champion` back to the previous version
  without approval. They record a reason in the registry history and tell the owner the
  same day.
- **Never:** nobody moves `champion` to a version whose source run failed the gate.

## Monitoring

These numbers come from a monthly forward backtest over July 2016 to May 2018, with no
future documents. See `reports/drift-summary.json` and
`reports/figures/drift-vs-metric.png`.

| Signal | Alert | Evidence |
|---|---|---|
| PSI, shipper mix against the Jul 2016–Jun 2017 reference | > 0.25, only in months with at least 30 orders | Max 0.264, in May 2018, a partial month with 14 orders. No month with at least 30 orders went above 0.25 |
| PSI, ship-country mix | Not used | Median 1.20, and above 0.25 in all 23 months. With about 30 orders spread over 21 countries this is sampling noise |
| Stock-lookup refusal share (needs no labels) | > 0.10 in a month | Every stock miss in the backtest was a refusal (32 of 32), so refusal share mirrors the metric (r = −1.00). It went over 0.10 in Jul 2017, Feb 2018 and Mar 2018. Grounded exact match fell to 0.879 in Mar 2018 while shipper PSI was 0.035 |
| Grounded exact match on a labelled monthly sample | Below the gate floor | Same floors as ADR-0002 |

**Retraining trigger.** For this model, "retraining" means rebuilding the index; the
method stays fixed. Rebuild the index monthly when new documents arrive, then re-run the
gate before promoting. Open a method review when the stock refusal share stays above
0.10 for two months in a row (this would have fired in March 2018), or when any family
falls below its floor on the labelled sample. A method review is not a retrain: the
given method can only change through the project's ADR process.
