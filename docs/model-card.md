# Model card: erp-doc-assistant (Task 04 document assistant)

- **Registered model:** `erp-doc-assistant` in MLflow (`sqlite:///mlflow.db`)
- **Champion:** version 1, index through 2017-12-31
- **Source run:** `forward-holdout-given` (`318f7d933c754aaf8564ae2b84e53b7c`), commit `36e69c9`
- **Owner:** Nic Gauci
- **Card version:** 1.1, after peer review (16 December 2026)

## In one line (for a manager)

The assistant looks up one fact about one order or one stock month and shows the source
document. On the frozen 2018 test it gave a correct, correctly sourced answer to:

- 100 % of order-number questions
- 96 % of "which shipper for customer X on date Y" questions
- 94 % of stock questions

When it is unsure it says so instead of guessing. It must not be used for counts, totals
across orders, or questions with dates written in words.

## Intended use

- **For:** finance and operations staff who need to look up one fact in the archived
  Northwind ERP documents. Covered facts are an order's total, its invoice contact and
  its shipper, and one product's stock for a given month. Every answer cites the document
  it came from, and staff check that citation before acting.
- **Not for:**
  - aggregate or count questions; these go to the parsed tables
  - credit, HR or any decision about a person
  - questions with dates in words (see Limitations)
  - any document template other than the four in the dataset

## Model

This is the notebook's model, unchanged:

- document-type classifier: char 3–5-gram TF-IDF with LinearSVC
- BM25 retrieval with the stop-word list
- a +1000 boost for an order id or month found in the question, and +500 for routing by
  document type
- a rule-based reader of the top document

There is no LLM. A registered version is the configuration, the package source and an
index window. The index is rebuilt from the documents available up to `index_through`.

## Data

- **Source:** Kaggle `ayoubcherguelaine/company-documents-dataset`, Apache-2.0,
  synthetic (generated from Northwind).
- **Contents:** 2,676 PDFs dated July 2016 to May 2018. The supplied CSV is not used,
  because its decimals are broken.
- **Data SHA-256:** `62571809eecde005a366b889fd6cf9a9469d48cfc24b0fa38bec59197a92f656`
- **Holdout:** questions dated from 2018-01-01. 1,343 questions, SHA-256
  `be63e9304b126145030306bc120801a60a4cecfaecfc9cf35d8a4842a5913cbf` (ADR-0001).
- **Personal data:** contact names are fictional, but they are treated as personal data.

## Metrics

Metric: grounded exact match, which needs the right answer and a relevant cited document.
Brackets are 95 % bootstrap intervals.

| Split (MLflow run) | id lookup | paraphrase | stock lookup |
|---|---|---|---|
| Random 30 % (`62bf57a4…`) | 1.000 | 0.972 [0.947, 0.988] | 0.962 [0.941, 0.982] |
| **Forward 2018 holdout** (`318f7d93…`) | **1.000** | **0.958** [0.932, 0.981] | **0.935** [0.905, 0.963] |
| Gate floor (ADR-0002) | 0.95 | 0.90 | 0.88 |

- Dates written in words: 0.152 [0.114, 0.197].
- Type classifier accuracy: 1.000 on both the random split and the forward split.

## Limitations

- **Dates in words.** "12 June 2017" instead of "2017-06-12" drops paraphrase answers
  to 15 %.
- **Stock refusals.** Stock misses were all refusals: 32 of 32 in the monthly backtest.
  They are worst in busy months, when there are more products per report; the low was
  0.879 in March 2018.
- **Counts.** Counts and totals across orders cannot come from top-k retrieval.
- **Inferred availability.** Availability dates are inferred from printed dates. The data
  is synthetic and uses one template per document type. A new template would break the
  regex reader silently.

## Monitoring (ADR-0003)

- **Stock refusal share.** Alert above 0.10 in a month. This needs no labels.
- **Shipper-mix PSI.** Alert above 0.25, only in months with at least 30 orders.
- **Labelled monthly sample.** Alert when it falls below the gate floors.
- **Ship-country PSI is not used.** It is above 0.25 every month from sampling noise alone.

## Governance and accountability (added after peer review)

A passing CI run is a technical check. It does not decide anything on its own; a named
person approves every change.

| Change | Who approves | What they must check first |
|---|---|---|
| Promote a version to `champion` | Model owner (Nic Gauci) | A passing GitHub Actions `make ci` run for that commit; the MLflow source run; that the version's index window was justified before scoring |
| Change the dataset, the holdout or its fingerprints | Model owner, through a new ADR in `docs/decisions/` | Why the change is needed; the old and new fingerprints; that the model was not tuned to pass the gate |
| Change the configuration or the gate floors (`config/*.yaml`) | Model owner, through a new ADR | The effect of the change on every family, with bootstrap intervals, before it merges |
| Roll back `champion` | Engineer on call, no approval needed | The reason is recorded in `reports/registry-history.json` and the owner is told the same day |
| Use the assistant for a new purpose (for example credit decisions) | Not allowed under this card | A new card, a new risk classification (Entry 1) and a new ADR |

**Impact review.** The model owner reviews the effect of every approved change. They
compare the monthly monitoring signals before and after, and they record the result in
the ADR. If the assistant is deployed in a company, the deployer names a business owner
(for example the finance operations lead), and that person countersigns promotions and
new uses. In this student project the owner and the reviewer are the same person, and
that is a limitation.

## Rollback (for the engineer on call)

1. Check the current champion:
   `MlflowClient().get_model_version_by_alias("erp-doc-assistant", "champion")`
2. Roll back to the previous version, here v1:
   `set_registered_model_alias("erp-doc-assistant", "champion", "1")`
3. Record the reason in `reports/registry-history.json` and tell the owner the same day.

Rollback needs no approval. Promotion needs a passing GitHub Actions `make ci` run
(ADR-0003). The rollback drill on 15 December 2026 moved the alias v1 → v2 → v1.

## Peer review

- **Reviewer:** another ARI3217 student, on 16 December 2026.
- **Reader served worst before review:** the regulator. The card named an owner but not
  who approves promotions, data or configuration changes, or who reviews their impact.
  "Passing CI alone does not establish human accountability."
- **Change made:** added the "Governance and accountability" section above.
- **Also noted, not changed:** the monitoring thresholds are monthly rather than
  immediate. This fits monthly index refreshes, but it is a limitation for incidents
  within a month.
