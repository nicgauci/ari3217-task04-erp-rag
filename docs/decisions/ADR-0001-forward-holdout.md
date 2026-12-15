# ADR-0001: Freeze a forward-in-time holdout from 1 January 2018

Status: accepted, 15 December 2026 (Entry 2, Session 05)

## Context

The given pipeline was only ever scored on a random golden set: 200 questions drawn
from every month, with an index that holds every document. In production, the index on
any day only holds documents that exist by then, and the questions are about recent
business. The dataset covers July 2016 to May 2018 (830 orders).

## Options considered

1. **Random split.** Draw 30 % of the questions at random and use the full index. It is
   simple and matches the notebook, but it mixes 2016 and 2018 questions and lets the
   index contain documents dated after the question.
2. **Forward split, last five months (chosen).** Every question whose documents are dated
   on or after 2018-01-01 (January to May 2018). Each month is scored on an index
   rebuilt from documents available by that month's end.
3. **Forward split, last quarter only (March to May 2018).** This is cleaner in time, but
   May 2018 is a partial month with 14 orders, so it would leave about 600 questions and
   wider intervals.

## Decision

Option 2. The holdout uses the notebook's own question templates applied to every order
and stock row in the window: 1,343 questions (785 id lookups, 264 paraphrases,
294 stock lookups). Six paraphrases are dropped because the same customer had two
same-day orders with different shippers, so they have no single right answer.

Recorded in `config/config.yaml`:

- start 2018-01-01
- SHA-256 `be63e9304b126145030306bc120801a60a4cecfaecfc9cf35d8a4842a5913cbf`
- data SHA-256 `62571809eecde005a366b889fd6cf9a9469d48cfc24b0fa38bec59197a92f656`

The file `holdout/holdout-2018.json` is committed. `make validate` fails if the file or
the data no longer match these fingerprints.

## Consequences

- **Availability dates are inferred.** Invoices and purchase orders count as available
  on the order date, shipping orders on the shipped date, and stock reports at month end.
  These are not real publication times.
- **The holdout is not fully prospective.** I chose it after reading the notebook's
  results (Entry 1). I froze it before choosing the gate metric or threshold
  (ADR-0002), and I have not changed the model since.
- **The type classifier is not retrained here.** It is scored on a forward split only as
  a check: trained on pre-2018 documents, it scores 1.000 on 2018 documents.
