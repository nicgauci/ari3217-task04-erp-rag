# Entry 1 working notes

Deadline: Monday 23 November 2026. Submission time still to be confirmed.
Learning session: 19 November 2026. These are working notes, not a finished diary.

## Purpose and scope

Monitoring/load milestone complete. Controlled test: 240/240 HTTP completions,
zero HTTP errors, 240 unique prediction IDs and 240 new persisted audit rows
(4 before, 244 after). Four clients each one request/s, 60.2 seconds, achieved
3.99 requests/s; end-to-end p95 41.636119 ms. This is Ubuntu loopback-to-Docker,
warm service, including durable logging, excluding SSH tunnel and cold start.
Dashboard visually verified in Safari: 244 stored predictions, 33 total refusals,
mean 56.1 question characters, handler p95 34.5 ms over 240 post-restart samples.
Handler latency excludes network/serialization; do not mix it with client p95.
HTTP completion does not prove answer accuracy; intentional refusals return 200.
Image now 236,482,369 Docker-reported bytes, ARM64; full ID in monitoring-summary.
Four audit rows survived restart, with process timing metrics correctly reset.
Reports copied locally, dashboard values exported as PNG/SVG panel (not browser
screenshot), service-evidence.md table created. Source implementation 8f7127c.
Student has not yet discussed what this dashboard can and cannot establish.

Monitoring implementation deployed from commit 8f7127c. SQLite audit records
include UUID, question, answer/refusal, citation, model version, question length,
compute time and VM-clock UTC timestamp. Commit before returning successful
responses; database is in the mounted reports directory. Prometheus exposes
request count by outcome, handler latency including logging, question-character
histogram. `/dashboard` reads persistent counts and recent process-local handler
timings; `/stats` describes scope. Metrics reset on restart; audit rows persist.
Thirteen local tests pass. Real HTTP checks and metrics checks passed; four
prediction rows survived explicit container restart. The previous service version
did not persist predictions, so no claim is made for logging earlier requests.
Controlled load scenario currently running: 240 questions, four simulated staff,
one request each per second; 200 original golden questions, ten date variants,
thirty missing/unsupported/aggregate cases. Latency uses monotonic clocks on
Ubuntu host to Docker, includes network and durable logging; no SSH tunnel cost.
This is a declared synthetic peak scenario, not observed real business traffic.
VM NTP service is active but clock was not synchronized; avoid treating its audit
wall timestamps as precise real-world timing. Monotonic latency is unaffected.

Container milestone verified in Ubuntu ARM64 Docker. Source snapshot 4b8e4f4 plus
CLI path fix committed as 6279540. Successful build and installed `erp-build`
reproduce full golden hash and grounded 100%/90%/100%; date recall@1 stays 17.5%.
Four actual HTTP checks pass: total 291.55 with invoice_10973; missing Alice Mutton
December 2016 refuses; aggregate question refuses; unsupported discount refuses.
Service health reachable from Mac via localhost-only SSH tunnel at port 8890.
Runtime runs as student UID, not root. Host data and reports mounted persistently.
Evidence copied to local reports: container-image.json, container-checks.json,
container-baseline-results.json, container-build.log, container-startup.log,
container-summary.json and first-attempt log. Exact image size/ID in summary.

Container first attempt exposed a real interface/configuration mismatch: service
used ERP_DATA=/data while build command assumed project/data (/app/data), causing
PermissionError in validation. Assistant fixed CLI to accept --data and ERP_DATA;
rebuild and all checks passed. Baseline method unchanged. Describe as a packaging
issue found during testing, with attribution; ask student to explain before
using it as a personal reflection. Initial readiness curl resets occurred while
server started; later health and HTTP checks passed.
No realistic load, p95, persistent prediction log or monitoring dashboard yet.

Container preparation started. Ubuntu VM `vm` is running; SSH first-contact host
verification and login remain incomplete (no existing ~/.ssh/known_hosts).
GUI showed student login; user asked to sign in locally without sharing password.
No SSH verification bypassed and no credentials stored. Docker not yet built.

Prepared FastAPI service `/ask` and `/health`, Dockerfile and candidate Linux
requirements. Service calls unchanged baseline, with explicit refusal boundaries
for unsupported fields, aggregate counts and absent stock product-months. The
last implements the user's unknown-not-zero decision around the baseline; baseline
method remains unchanged. Service tests cover invoice answer/citation, missing
stock, aggregate refusal and unsupported discount. Full suite: 11 tests pass.
These are function/integration checks, not yet HTTP/container verification.
Image size, Linux dependency installation and container scores remain unverified.

Fresh-copy reproduction completed successfully by assistant using
`scripts/reproduce.py`. Local Git repository created; source commit
`3e4d946` (full ID in report). Fresh local clone, new isolated Python 3.13.5 venv,
36 exact pinned requirements downloaded and installed; installed package ran
after re-extracting all PDFs with cache=False. Same complete golden fingerprint
and 100%/90%/100% grounded family scores; date variant 17.5% recall@1 remains.
Seven tests pass; dependency check passes. No dataset files or .env tracked.
Reports: `reports/reproduction-results.json`, `reports/reproduction.log`.
Scope: same Mac/interpreter version; raw dataset shared via symlink, no text cache
copied; not Linux/container reproduction or independent data-source validation.
User has not yet discussed or run this reproduction; attribute assistant work
accurately in the AI-use disclosure. Earlier unfinished-status notes describe
historical state and are superseded by this result.

Data audit script/report added: `scripts/check_data.py`,
`reports/data-checks.json` and `reports/data-checks.md`. Three listed quirks have
counts: 830 CSV invoice rejections / 830 PDF passes; 809 order IDs with three
document types and 21 with two; 13 shortened monthly names. Table distinguishes
implemented guard from unfinished safeguards (no claim all traps are guarded).
Additional investigation: category reports cover 1,162 distinct product-month
pairs across 77 products and 23 months; the union-product × month comparison grid
has 1,771 combinations, 609 unrepresented. This does not establish erroneous
missing records or zero inventory. Example Alice Mutton absent in December 2016;
check raw extracted report text as well as parser output. Reporting cause unknown.
User has not yet run/discussed the audit. This is an additional coverage warning
not explicitly listed in Part A's known quirks, rather than a baseline-method fix.

Thin-client notebook created separately:
`notebooks/04_erp_document_rag.client.ipynb`. Three code cells import the installed
package, read YAML, build pipeline, show family scores/fingerprint/timings and
answer order 10973 total with citation. All cells executed in order in a fresh
Python process using the existing environment; answer 291.55, invoice_10973.
This checks cell code, not the user's VS Code kernel selection or a clean install.
Walkthrough notebook preserved. User has not yet run the new client notebook.

Installable package milestone: `pyproject.toml` declares src layout, exact direct
dependencies and `erp-build` entry point; standard wheel installation into the
existing venv works. Installed command reproduces 100/90/100 grounded scores and
full golden hash. Local dependency consistency check passes. Seven tests passed
after CLI refactoring. Existing user-run report preserved separately as
`reports/packaged-baseline-user-run.json` before assistant command verification.
README documents install and run commands. This is installation into an existing
environment, not a clean-environment or fresh-copy verification.

Setup issues observed and handled: editable install metadata was present but src
path was absent from Python sys.path (underlying cause not established); standard
wheel installation works. `.venv/bin/activate` contained an unquoted VIRTUAL_ENV
path with spaces, causing bash export errors. Quoted that path and verified the
export errors disappear. Bare command discovery still fails because the parent
folder `26:27` contains a colon, a PATH separator. Use explicit executable paths
such as `.venv/bin/erp-build`; do not claim activation fixes PATH discovery. This
local patch is not a portable environment creation strategy. User has not yet
tried the installed command.

Packaged baseline learning increment: `src/erp_rag/baseline.py` builds isolated
pipeline state with the original parsers, golden-set generation, classifiers,
retrievers, query rules, reader and evaluation functions. Fourteen function
bodies/signatures are audited against the saved notebook using AST comparison.
Display-only notebook code omitted.
`scripts/build_baseline.py` uses YAML settings and writes
`reports/packaged-baseline-results.json`. Local assistant verification: same full
golden hash, 100%/90%/100% grounded family scores; written-out dates 17.5% recall@1.
Classifier training 0.556s; index construction 0.139s in this run, excluding
document extraction and evaluation; these are local timings, not service latency.
Regression test compares against earlier saved notebook evidence, including
golden fingerprint and known date weakness. Seven tests now pass.

First packaging attempt failed because assistant omitted FIELD_PATTERNS, a
notebook-level dependency used by the reader. Moved the unchanged constant into
the pipeline scope; rerun and regression check passed. This is an assistant-made
packaging omission caught by verification, not a defect in the lecturer method
or a student-discovered failure. Can discuss only with accurate attribution.
Installable project metadata, full thin-client notebook, container and fresh-copy
verification still remain. User has not yet executed the new build command.

Invoice format safeguard added in `src/erp_rag/checks.py` and called by the
document-loading command. It requires exactly one complete `TotalPrice` line
containing a decimal amount, rejecting missing, ambiguous or damaged text with
an identifying error. The given extraction functions remain unchanged.
Six focused tests pass, including missing decimal punctuation, lossy CSV-shaped
text, trailing garbage, duplicate total lines and absent total. Assistant checked
the real data: 830/830 extracted PDF invoices pass; 830/830 supplied CSV invoices
are rejected. Results: `reports/invoice-format-check.json`. This demonstrates
format validation, not numeric correctness or arithmetic consistency. User has
not yet run the tests or updated document command themselves.

First packaging increment: `src/erp_rag/extract.py` contains `get_raw_dir` and
`extract_all`, verified by AST comparison to match the saved notebook functions.
Added explicit configuration and `scripts/check_documents.py`, reading the
existing YAML. Assistant-run command loaded all 2,676 documents with expected type
counts using the existing text cache (0.067 seconds in this run). This is cached
loading, not extraction/training/service timing. Full package, training command,
unit tests and thin-client notebook are still to be completed. Student has not
yet run this new command or explained the packaging step.

Working copy saved and filesystem-verified:
`notebooks/04_erp_document_rag.working.ipynb`. All 16 code cells contain saved
outputs. Its code-cell sources match the currently saved original. Both were
saved after execution, so this comparison alone does not prove equivalence to
the lecturer's pristine upstream notebook. Execution counts contain repeats;
fresh-kernel top-to-bottom verification is still required for reproducibility.

Understand and verify the supplied Task 04 document-search baseline, then package,
test, containerise and monitor it for Entry 1. Preserve the given baseline method;
do not tune or replace it. Notebook execution alone does not complete Entry 1.

## Evidence observed together in VS Code

The following outputs were visible during screen checks. Notebook outputs are
currently unsaved in the editor; preserve them in a working copy. They are not yet
linked to a project commit or independently reproduced in a fresh installation.

| Stage | Observed result | Meaning and limits |
|---|---|---|
| PDF extraction | 2,676 PDFs; 830 invoices, 830 purchase orders, 809 shipping orders, 207 stock reports; displayed extraction time 22 seconds | Text was extracted successfully. This is extraction time, not request latency or model training time. |
| Lossy CSV check | 200 sampled invoice-total strings: 0% found in supplied CSV text; 100% in fresh PDF text | The supplied CSV damages numeric formatting. This searches combined text, not each total in its corresponding invoice; it is not a full field-level accuracy check. |
| Document-type classifier | Held-out accuracy 1.0000 on 803 documents: 249 invoices, 249 purchase orders, 243 shipping orders, 62 stock reports | Given code uses a stratified random 70/30 split. This checks document classification, not question answering; it is not forward-in-time evaluation. |
| Field parsing | 830 invoices, 809 shipping orders, 2,314 stock rows | Extracted fields become structured tables. |
| Consistency checks | Totals agree across 809 matched orders; stock quantities agree across 968 matched product-month pairs | Agreement is on matched records; do not imply coverage of unmatched or truncated names. |
| Shortened product names | 13 distinct monthly-report product names differ from category-report names | A known data quirk that can prevent matching by exact name; further investigation required. |
| Golden set | 200 questions: 120 ID lookup, 40 paraphrase, 40 stock lookup | Generated expected answers and relevant-document IDs. Template wording limits realism; generating these questions is not an answer-quality result. |
| Retrieval scoreboard | BM25 with stop words removed: ID-lookup recall@1 displayed 0.27; recall@5 1.00 | A relevant document is always in the first five for this family but often not first. Values are rounded; obtain exact counts before reporting them. The notebook's recall@5 means any relevant document found in the top five. |

Separate learning rerun: `reports/learning-run-2026-11-19.txt`, produced by
`scripts/learn_baseline.py`. It executes original code cells without changing their
source and adds a worked lookup. Existing extraction cache was used. It is not a
container or fresh-copy verification. Its grounded-score results are available,
but we have not yet walked through that section together.

## Student observations and understanding

- Student chose that an office worker should check the cited document before
  acting. Asked why instead of automatic action, student said: "cause we cannot
  trust the system until now". Interpret as insufficient demonstrated reliability
  for automatic business action, supported by 90% grounded paraphrase score and
  17.5% first-result recall on written-out dates. Proposed workflow is online
  assistance with human review and clerk decision ownership. The prototype
  returns answers/citations; it does not technically enforce an approval step
  or implement business actions. Do not claim that human review makes every
  decision correct or that future perfect trust has been established.

- On discussing monitoring, student said fast responses with no errors do not
  necessarily prove correct answers. Asked for an unseen quality problem, they
  suggested "decimals?". Clarified that damaged decimals could corrupt numeric
  answers without slowing the service, while the implemented invoice-format
  guard helps catch this particular failure. Citation correctness and date-format
  sensitivity still require quality evaluation beyond service-health panels.
  This supports reflection prompt: what a healthy dashboard can miss.

- On 20 November, inspected Safari's saved response to the user's manual POST
  /ask request (response header dated 19 November 20:23:08 UTC): total for order
  10973 answered 291.55 with invoice_10973, refused=false, HTTP 200, model version
  0ddbad71d74711ab51486fb05fbc47b87962e9effe7ddff1fd43cc2bf7557d2f.
  This verifies the displayed prior response, not a new request on 20 November.

- Asked whether to report zero or unavailable for Alice Mutton's absent December
  2016 stock quantity, student chose "say the report is unavailable". Clarify
  that reports exist: the product's quantity is unavailable within them.
  Decision: preserve unknown quantity and report insufficient evidence, rather
  than treating absence as zero. This is a chosen policy, not yet implemented
  as an additional stock-coverage guard or general refusal mechanism.

- User ran data audit; screen verified 830 PDF format passes, 830/830 CSV
  rejections, 809 orders sharing three types, 13 shortened monthly names,
  coverage 1162/1771 and Alice Mutton present in 0/9 December 2016 extracted
  stock-report texts. Reports saved. Discuss missing-versus-zero interpretation
  with student before treating this as their explained design decision.

- User completed and saved the thin-client notebook. Screen confirms grounded
  family scores 1.0/0.9/1.0, full matching golden fingerprint, classifier 0.604s,
  index 0.148s, order 10973 total 291.55 with invoice_10973 citation. Filesystem
  confirms all three code cells have saved outputs and no saved error outputs.
  Client now demonstrably calls the installed package. Repeated execution count
  on last cell means this alone is not a fresh-kernel reproducibility claim.

- User's installed `erp-build --project ./ARI3217-Task04` run screen-verified:
  100%/90%/100% grounded family scores, matching full golden hash; classifier
  training 0.555s, index construction 0.164s, written-out-date recall@1 17.5%.
  Command returned normally and saved report. This confirms installed-command
  operation in the existing Mac environment; no clean-environment claim.

- User ran packaged build command; screen verified grounded scores 100% ID,
  90% paraphrase, 100% stock; 200-question full fingerprint matches earlier
  notebook evidence. User run timings: classifier training 0.555 seconds,
  search-index construction 0.139 seconds. Written-out dates recall@1 17.5%.
  Report saved to `reports/packaged-baseline-results.json`. This is local
  notebook-to-package numerical agreement, not fresh-install reproducibility or
  latency. These user-run timings supersede assistant-run timings for the diary.

- Student explained the value of failing loudly in their own words: "stopping
  with an error is better becuase we can stop to fix the error rather than
  continuing with a damaged amount throughout making the searches later not
  reliable". This supports the decision to reject malformed amounts early;
  more precisely, damaged amounts threaten downstream numeric answers even
  when document retrieval succeeds. The student did not claim all amounts
  were arithmetically validated by the format guard.

- User reran updated document command; screen confirms all 830 actual PDF
  invoices pass decimal-total format validation, 2,676 documents loaded,
  cache=True. Displayed loading/check time 0.050 seconds, not training time.

- User ran invoice safeguard tests in VS Code; screen-verified result:
  `6 passed in 0.01s`. This confirms successful execution of the tests, including
  intentional malformed-input rejection; it does not mean malformed inputs were
  accepted. Updated command with all-real-invoice validation not yet user-run.

- Student ran `scripts/check_documents.py` from VS Code terminal; screen verified
  all expected counts (2,676 total), cache=True, 0.046 seconds loading. This is
  the first user-run packaged extraction check, not model training. Earlier
  automatic environment activation printed bash export/identifier errors;
  explicit `.venv/bin/python` execution nevertheless succeeded. Activation cause
  not yet inspected; investigate rather than assuming the environment is fully
  portable. User working notebook was open in the same screen check.

- Summary cell completed and screen-verified: Trap 2 top-five 1.00 versus
  first-result 0.27; Trap 3 exact match 1.00 versus grounded 0.90;
  Trap 4 template 0.90 versus written-out-date 0.17 displayed;
  Trap 5 any-hit 0.87 versus correct count 0.00. Summary figure displayed.
  Golden fingerprint prefix 92e859abed6109c9, 200 questions, 2,676 indexed
  documents and 4,287 TF-IDF terms visible. User has now walked through Parts A/B
  through Section 8. Original notebook still shows unsaved changes; preserve
  execution outputs via Save As to a working notebook before ending the session.

- Student's own explanation after discussing the aggregate example: "we choose
  the full table because we can see and search through each row and find all 19
  matching orders tather than only 2". This supports a reflection on choosing a
  full-table count over counting a retrieved subset. The example is the observed
  Speedy Express / USA / 2017 row; it is not a new implemented routing feature.

- Trap 4 student reaction: expected date-format sensitivity, saying the system
  "understands more numbers than words". Explained that the concrete mechanism
  is matching document text, with no date-format normalisation; do not attribute
  surprise or the general claim that systems understand numbers better.
- Trap 5 user-run screenshot: 47 aggregate questions, each with at least six
  matching orders; any relevant document in top five displays 0.87, mean fraction
  of relevant documents retrieved 0.24, count-correct 0.00 (0/47). Notebook prose
  says 85% any-hit; observed rounded output is 87%. Need exact counts and commit
  provenance before final reporting; no cause of discrepancy established.
  Zero correct counts follows from this setup: at most five retrieved documents
  against at least six matching orders for every tested question. It does not
  show that all possible aggregate methods fail.

- Trap 4 screen-verified: original paraphrase recall@1/5/MRR displays
  0.90/1.00/0.95; lower-case/accent-free variant 0.88/1.00/0.94;
  written-out-date variant 0.17/0.57/0.30. These are formatted, rounded values;
  prior structured setup result is 0.175/0.575 for the date variant, so obtain
  exact values/counts from this user's run before final reporting. Notebook prose
  claims 0.20/0.62; user's displayed results differ. No cause established.
  Pooled original-golden-set recall@1 displays 0.98; it excludes reworded tests.
  Meaning-preserving date changes expose brittle matching. Capture student's own
  reaction before using surprise/learning claims in the diary.

- Section 8 first cell screen-verified: exact match 1.00 for all three families;
  grounded exact match 1.00 ID lookup, 0.90 paraphrase, 1.00 stock lookup.
  Grounded means both expected string and a citation listed as relevant in the
  current golden set; its relevant-document labels still need ambiguity review.
  Displayed constant-answer baseline: always returning United Package matches
  40% of 80 shipper questions without reading documents. This demonstrates why
  answer-string matches alone can overstate useful performance.

- Section 7 sampled aggregate comparison observed in VS Code (10 rows).
  Example: Speedy Express deliveries to USA in 2017: 19 relevant documents,
  only 2 relevant among the top five, retrieved-subset count 2 versus parsed-table
  count 19. All ten displayed retrieved-subset counts differ from table counts.
  This is an oracle count of relevant retrieved documents using golden labels,
  not an implemented natural-language aggregate-answering service. A fixed
  five-document context cannot enumerate a set with more than five records.

- Section 6 generation stub observed in VS Code: question about total price of
  order 10973; prompt version 1; 1,324 context characters; candidate document IDs
  invoice_10973, purchase_orders_10973 and order_10973. It assembles input for a
  possible future LLM and does not call one or generate an answer. Listed IDs
  are candidate sources, not proof that an answer has been supported.
- Student rejected trusting an answer supported by another person's order.
  This was a response to a guided hypothetical, not an independently discovered
  failure or a completed governance design.

- Section 6 first code cell completed in VS Code. Visible BM25 stop-word-removed
  rows: ID lookup exact match 0.27, refused 0.73, relevant citation 0.27;
  paraphrase exact match 1.00, refused 0.00, relevant citation 0.90;
  stock lookup exact match 1.00, refused 0.00, relevant citation 1.00.
  Lower routed-method rows were outside the screenshot; do not describe those as
  screen-verified here. Focus discussion on correct strings versus source support.
- Student correctly identified that an invoice-contact question should favour
  the invoice in Section 5.

- Section 5 output observed together: ID/month filtering alone displays ID-lookup
  recall@1 0.27 and recall@5 1.00. Adding type routing raises ID-lookup recall@1
  to 1.00; paraphrase recall@1 remains 0.90 and stock recall@1 remains 1.00.
  This is a comparison of supplied baseline variants, not a student-designed
  improvement or proof of general performance.
- Section 4 required a concrete example to explain. The student correctly
  answered that reading an invoice first would not provide the shipping details
  when the shipping document was third. Continue with one comparison at a time.

- Asked why PDFs were preferable to CSV, the student said: "because it can be
  interpreted easier". Discussion clarified that preserving decimal formatting
  and invoice amounts is the concrete issue. Do not present the assistant's
  polished explanation as an independently written student reflection.
- The student explained that the notebook is a supplied example for searching
  business documents and that we are checking whether it works and can be
  trusted. We clarified that the baseline method stays unchanged, while tests,
  packaging and operational safeguards are added.
- The student found the cell-by-cell terminology confusing without the overall
  purpose. The office-worker example helped: ask who delivered an order, find
  the shipping document, read its shipper and cite the source.
- No independent design decision or surprise should be invented. Ask for the
  student's reaction when a concrete failure is inspected.

## Potential reflection material, pending further investigation

- Convenience versus fidelity: ready-made CSV versus fresh PDF extraction.
- Finding a matching order is different from finding a document that supports
  the requested fact.
- High classification accuracy does not establish answer accuracy.
- A generated answer key may omit ambiguity and reward template-like questions.

## Remaining work

- Explain Section 5's observed comparison, then continue to Section 6.
- Explain reader, citations, aggregate questions and the five traps.
- Preserve original notebook; save user execution outputs in a working copy.
- Verify at least three listed data quirks with counts; investigate an unlisted
  quirk; implement at least one meaningful failing test or input check.
- Package unchanged baseline with configuration, run command and tests.
- Capture headline metric and relevant training/index-build timing separately.
- Verify fresh-copy reproduction with pinned dependencies and trace results to
  a commit. Investigate known written-out-date discrepancy before equivalence claims.
- Build Task 04 container, record image size and verify preprocessing consistency.
- Log predictions with version; expose request count, latency and input metric;
  apply realistic load and record online p95 latency or batch throughput.
- Obtain dashboard panel and four-layer architecture diagram.
- Compare capability patterns using measured latency, explicit daily-cost
  assumptions, decision ownership and failure behaviour.
- Verify applicable official AI Act source before assigning tier and actors.
- Check diary's forward-in-time evaluation requirement against task protocol;
  do not describe the baseline random classifier split as temporal evaluation.
- Confirm submission destination and cutoff time.
- Draft 400–600 words, addressing at least three reflection prompts, with tables
  and figures outside the word count; create 5–8 content slides and an own-voice
  video no longer than five minutes. Disclose AI assistance accurately.

## AI assistance record

The assistant has inspected local setup notes and notebook source, run the given
code through a helper script, viewed VS Code screenshots and outputs, explained
concepts, and maintained these notes. The student's measured investigation,
decisions and understanding must be distinguished from assistant suggestions and
earlier environment-only setup checks. No coursework has been submitted here.


## Preparation completed on 20 November 2026

This update supersedes the early remaining-work list above. The package, guards,
fresh-copy reproduction, ARM64 Docker deployment, durable prediction logging,
metrics, load test and dashboard evidence are complete. The monitored source is
8f7127c; recorded evidence is fbe979f. The retrospective monthly retrieval replay
is in 6800230: 55 questions (ID 34/34, paraphrase 10/12, stock 9/9). It uses inferred
document availability and was selected retrospectively; it is not an untouched
prospective holdout, and the given classifier retains its random split.

The student clarified a preference for automatic display of answers with the
source. No automatic modification of business records or decision-making is
authorized or implemented. Staff responsibility for consequential use is the
recommended office workflow. The student's replies support rejecting damaged
amounts early, consulting all rows for counts, and returning unavailable rather
than zero when a stock quantity is absent.

The 546-word reflection and disclosure, evidence tables, four-layer architecture,
pattern comparison and conditional AI Act assessment are drafted in output/entry-1.
A 500 ms review budget is an assistant-proposed scenario, not a measured limit or
student-approved service commitment. The EUR 0.05/hour cost rate and 8-hour online
versus 1-hour batch schedules are explicit illustrative assumptions, not quotes
or measured bills. Batch is an alternative design, not an implemented job.

The legal assessment uses official sources checked 20 November 2026: Articles
2(8), 3, 6, 50(1) and Annex III. Proposed ordinary lookup is assessed as non-high-risk
with interaction transparency, conditional on AI-system scope and intended use.
Nic is a prospective provider only if supplied under his own name; the adopting
company is the prospective deployer. Current pre-deployment research is assessed
separately. This is an educational assessment, not a blanket classification.

Remaining student actions: review and personalise the wording and assumptions,
record the slides in their own voice in under five minutes, confirm the course
submission destination and exact cutoff, and submit. No files have been submitted.

The student requested simpler English closer to their own explanations. The reflection was rewritten in that voice, preserving results and qualifications, and now totals 556 words including disclosure. The updated Word and PDF were rendered and all five pages checked.
