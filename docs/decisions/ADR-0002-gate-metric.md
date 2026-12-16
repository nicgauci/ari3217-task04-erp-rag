# ADR-0002: Gate on grounded exact match per family, floor = reference minus 0.05

Status: accepted, 15 December 2026 (Entry 2, Session 05)

## Context

The gate has to block any change that makes answers worse on the frozen 2018 holdout
(ADR-0001). The model is given and must not be tuned to pass. All numbers below are from
MLflow runs in the experiment `entry2-honest-gate`, using the forward split with 1,343
questions. Intervals are 95 % percentile bootstraps with 2,000 resamples.

| Metric on holdout | id lookup | paraphrase | stock lookup |
|---|---|---|---|
| **Grounded exact match**, given pipeline | **1.000** [1.000, 1.000] | **0.958** [0.932, 0.981] | **0.935** [0.905, 0.963] |
| Exact match, given pipeline | 1.000 | 0.977 [0.958, 0.992] | 0.935 |
| Recall@5, given pipeline | 1.000 | 1.000 | 1.000 |
| Baseline: BM25 raw tokens, grounded | 0.010 | 0.943 [0.917, 0.970] | 0.813 [0.765, 0.857] |
| Baseline: most common pre-2018 answer, exact match | 0.157 | 0.428 | 0.075 |
| Candidate: hybrid RRF, grounded | 0.218 | 0.958 | 0.789 |
| Candidate: hybrid RRF, recall@5 | 1.000 | 1.000 | 1.000 |

## Options considered

1. **Recall@5.** Rejected. It is 1.000 for every family under both the hybrid candidate and
   the filter without type routing. The gate would have passed a change that cuts id-lookup
   answers from 1.000 to 0.218, because the reader only reads the top document
   (notebook Trap 2).
2. **Exact match.** Rejected. It counts the right string from the wrong document as correct:
   on paraphrases 0.977, against 0.958 when grounded. About 2 points of paraphrase
   "correct" answers cite another order. A constant "most common shipper" answer already
   scores 0.428 (Trap 3).
3. **Grounded exact match (chosen).** The answer must equal the truth and cite a relevant
   document. It is the only metric of the three that separates the given pipeline from
   both candidates.

## Threshold

The floor for each family is the reference score minus 0.05, rounded down. 0.05 is the
drop the notebook spine allows.

| Family | Floor |
|---|---|
| id lookup | 0.95 |
| paraphrase | 0.90 |
| stock lookup | 0.88 |
| paraphrase, date in words | 0.10 (reference 0.152 [0.114, 0.197]); a known weakness, gated only against getting worse |

The floors sit below the lower bound of each interval (0.932 and 0.905), so random
variation does not trip them. They also block the hybrid candidate on two families. The
gate lives in `config/gate.yaml` and runs as `make gate`.

## Known limit

On paraphrases, the BM25-raw baseline (0.943) is above the 0.90 floor and inside the
given pipeline's interval. This gate cannot tell the given pipeline from a much simpler
retriever on that family. Paraphrases are easy for any BM25 because the ISO date acts as
a key. The id-lookup floor is what rejects that baseline.

## Consequences

If the given pipeline ever fails this gate, the model is not changed. I either rebuild
the index on a window justified before scoring, or I argue for a different threshold in
a new ADR.

## Reproducibility note (16 December 2026)

The first GitHub Actions run (Linux x86) reproduced every grounded score, but the
written-out-date recall@1 was 0.200, not the 0.175 measured on the Mac (Apple ARM).
One of the 40 reworded questions has its top two documents tied at 532.9388, and the
two platforms order that tie differently. The 0.10 floor and the 0.05 margins are wider
than one question, so the gate result does not depend on the platform. The reproduction
test now allows a difference of exactly one question.
