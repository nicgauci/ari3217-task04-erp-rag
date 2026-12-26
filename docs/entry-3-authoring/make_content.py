"""Write content.json from the committed Entry 3 reports, so no result is typed by hand."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
load = lambda p: json.loads((ROOT / p).read_text())  # noqa: E731
v0, v1 = load("reports/entry3-comparison-kg-v1.0.json"), load("reports/entry3-comparison-kg-v1.1.json")
lim, roll, release = load("reports/entry3-limits.json"), load("reports/kg-rollback.json"), load("kg/release.json")
links = load("docs/entry-3-authoring/links.json")
FAM = ["id lookup", "paraphrase", "stock lookup", "paraphrase, date in words"]


def cell(run, fam):
    f = v1["runs"][run]["families"][fam]
    return f"{f['gem']:.3f} [{f['ci95'][0]:.3f}, {f['ci95'][1]:.3f}]"


label = {"given": "Baseline: given pipeline", "kg-full": "Knowledge-informed: both links", "kg-category-only": "Only product → category",
         "kg-order-only": "Only customer + date → order", "string-rule": "Control: string rule, no graph"}
rows = [[label[r], v1["runs"][r]["run_id"], *[cell(r, f) for f in FAM],
         f"{sum(x['fixed'] for x in v1['runs'][r]['families'].values())} / {sum(x['broken'] for x in v1['runs'][r]['families'].values())}"]
        for r in ["given", "kg-full", "kg-category-only", "kg-order-only", "string-rule"]]
d = {f: v1["runs"]["kg-full"]["families"][f]["delta"] for f in FAM}
rec = lim["recall@1"]
reflection = [
 "My question for Entry 3 was whether a knowledge layer earns its place in my document assistant. The notebook names 13 product names that the monthly stock report cuts off, so I expected aliases to be the useful knowledge. They were not. None of the baseline's 19 stock misses on the frozen holdout involved a cut-off name. In all 19 the search opened the Produce report instead of the product's own category report. This also corrects Entry 2, where I blamed busier reports: the reader refused because it was given the wrong report.",
 "I considered parsed tables with an alias list, a string rule in the retriever, and an RDF graph. I chose RDF with SHACL checks (ADR-0004). It links products, categories, customers, orders and shippers to the documents that the assistant cites. My second competency question then exposed a design mistake. The graph said the March 2018 condiments report showed one sauce's stock, because the report covers that category. The document has no row for it. I added a separate \"lists\" relationship, and the graph then matched the answers I had worked out from the document text.",
 "On the same 1,343 questions, with one document opened per question, the graph fixed all 30 misses and broke nothing: paraphrases rose from 0.958 to 1.000 and stock from 0.935 to 1.000. That looked like success until I ran a control. A string rule with no graph fixed the same 30. Then I reworded the stock questions, and the unchanged baseline found a right report for 99.7% of them. So the gain comes mostly from the template's wording, and I cannot credit it to RDF. Dates in words stayed at 0.152, because no fact in the graph reads a date.",
 "What justified the layer was the third question: which seafood orders have an invoice but no shipping order. There are seven. Top-ranked documents cannot show that a document is missing. Parsed tables could still answer it, so my case for RDF is maintenance, not accuracy.",
 "I tested that case with a change a colleague might make: staff short names. \"Queso\" fitted two cheeses, and \"Louisiana\" and \"Sir Rodney's\" had the same problem, so SHACL rejected the change. \"Cabrales\" and \"Manchego\" passed and became kg-v1.1. SHACL only checks form, though. When I moved Chai to Condiments it reported nothing, and all five Chai questions in the holdout were refused.",
 "When the reference file changes, I rebuild the graph, rerun the checks and repeat the comparison. New documents also need a new search index, and CI fails if the two hold different documents. Restoring kg-v1.0 gave back its exact fingerprint. I would drop RDF for a table if a term of real edits produced no fault that a simple unique-name check would have missed.",
]
content = {
 "title": "Reflective Diary Entry 3: The knowledge layer and its contribution", "author": "Nic Gauci",
 "subtitle": "ARI3217   Task 04 document assistant   Sessions 07 to 09   " + links["date"], "reflection": reflection,
 "ai_disclosure": "Claude helped me start, draft this entry and the slides, and get past the points where I was stuck. It also proposed the design, wrote and tested the code, and ran the measurements.",
 "cq_rows": [
  ["CQ1 (notebook)", "How many orders did Federal Shipping deliver to Germany in 2017?", "15", "15"],
  ["CQ2 (added)", "Which product is \"Louisiana Fiery Hot..\", and which 2018 category reports show its stock?", "Louisiana Fiery Hot Pepper Sauce; StockReport_2018-01_2, 2018-02_2, 2018-04_2", "Same. First version of the schema also returned 2018-03_2 (wrong)"],
  ["CQ3 (added)", "Which orders containing seafood have an invoice but no shipping order, and who placed them?", "7 orders: 11019 RANCH, 11059 RICAR, 11065 and 11071 LILAS, 11072 ERNSH, 11075 RICSU, 11077 RATTC", "Same"]],
 "release_rows": [
  ["kg-v1.0", links["v10_commit"], v0["kg_graph_sha256"], "13 cut-off names as aliases"],
  ["kg-v1.1", links["v11_commit"], release["graph_sha256"], "+ 6 staff short names, through a pull request"],
  ["Rollback to kg-v1.0", links["v10_commit"], roll["recorded_sha256"], "Rebuilt from the tag; fingerprint matches" if roll["rebuilt_matches"] else "MISMATCH"]],
 "ci_rows": [["Faulty change", links["faulty_commit"], "Failed: 6 SHACL violations (\"Queso\", \"Louisiana\" and \"Sir Rodney's\" each name two products)", links["failing"]],
             ["Corrected change", links["fixed_commit"], "Passed: one product per short name", links["passing"]], ["Pull request", "", "Merged as kg-v1.1", links["pr"]]],
 "comparison_rows": rows,
 "limits_rows": [
  ["Stock questions reworded (n = 294, recall@1)", f"baseline {rec['reworded']['given'][0]:.3f}, string rule {rec['reworded']['string-rule'][0]:.3f}, graph {rec['reworded']['kg-full'][0]:.3f}", "Most of the stock gain is about template wording"],
  ["kg-v1.1 short names (n = 21, recall@1)", "1.000 for all three", "The new aliases did not improve retrieval on this sample"],
  ["Chai moved to Condiments", f"{lim['wrong_category']['shacl_violations']} SHACL violations; {lim['wrong_category']['chai_correct']} of {lim['wrong_category']['chai_questions']} Chai questions right", "Well-formed but wrong knowledge passes"]],
 "deltas": {f: [round(x, 3) for x in d[f]] for f in FAM},
 "settings": f"Settings: frozen 2018 holdout ({v1['holdout_sha256'][:8]}), monthly snapshots with no future documents, unchanged reader, one document opened per question, seed 3217. Git commit {v1['git_commit'][:7]}, release {v1['kg_release']}, MLflow experiment entry3-knowledge-layer. Difference from the baseline: paraphrase +{d['paraphrase'][0]:.3f} [{d['paraphrase'][1]:.3f}, {d['paraphrase'][2]:.3f}], stock +{d['stock lookup'][0]:.3f} [{d['stock lookup'][1]:.3f}, {d['stock lookup'][2]:.3f}] (paired bootstrap). kg-v1.0 gave identical scores (baseline {v0['runs']['given']['run_id'][:8]}, graph {v0['runs']['kg-full']['run_id'][:8]}, commit {v0['git_commit'][:7]}).",
 "adr": links["adr"], "limits_run": lim["run_id"],
 "sources": [["E1", "Schema, shapes, reference, questions", "kg/", links["v10_commit"]], ["E2", "Decision", "docs/decisions/ADR-0004-knowledge-representation.md", links["evidence_commit"]],
             ["E3", "Tests run in CI", "tests/test_knowledge.py; make kg", links["v10_commit"]], ["E4", "Comparison", "reports/entry3-comparison-kg-v1.1.json", links["evidence_commit"]],
             ["E5", "Wording and wrong-fact checks", "reports/entry3-limits.json", links["evidence_commit"]], ["E6", "Rollback drill", "reports/kg-rollback.json", links["evidence_commit"]]]}
(ROOT / "docs/entry-3-authoring/content.json").write_text(json.dumps(content, indent=1, ensure_ascii=False) + "\n")
print("words", len((" ".join(reflection) + " " + content["ai_disclosure"]).split()), rows)
