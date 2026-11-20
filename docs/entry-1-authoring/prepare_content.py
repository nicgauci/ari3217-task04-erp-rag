from pathlib import Path
import json,re
r=Path('ARI3217-Task04')
paragraphs=[
"My Task 04 investigation examined whether a supplied document assistant could become a reliable office service. Initially, I needed help understanding why running the notebook was only the beginning. I now distinguish finding a document, reading an answer and demonstrating that the answer is supported. I chose automatic display of answers with citations, while leaving consequential business decisions to staff. The prototype does not change business records.",
"I retained the given retrieval and rule-reader method rather than tuning it. The original 200-question evaluation produced grounded exact match of 100% for ID lookups, 90% for paraphrases and 100% for stock questions. A fresh local clone and pinned environment reproduced these scores and the golden fingerprint. The monitored ARM64 container also matched them. Classifier training took 0.738 seconds and index construction 0.257 seconds in that container run. A separate retrospective monthly replay excluded future documents and scored 34/34 ID questions, 10/12 paraphrases and 9/9 stock questions. Its inferred availability dates and retrospective selection limit the conclusion.",
"The data checks made reliability concrete. All 830 supplied CSV invoices failed the new decimal-format guard, while all 830 PDF extractions passed. I chose early rejection because damaged amounts could contaminate later answers. This validates formatting, not arithmetic. I also counted 809 orders sharing three document types and 13 shortened monthly product names. Beyond the listed quirks, category reports covered 1,162 of 1,771 possible product-month combinations. Absence does not prove zero stock: Alice Mutton was absent from December 2016 reports. I therefore preferred an unavailable-information response. Counting questions similarly require all matching table rows: one example had 19 orders but only two retrieved matches.",
"Packaging exposed a practical failure. During the assisted container check, serving used /data while the build command assumed /app/data. The command failed with a permission error. Sharing the configured data location fixed this, and the repeated checks passed. This showed why success in an existing notebook is weaker evidence than a fresh installation and an actual container test.",
"I prefer online lookup over a daily batch because staff need answers while handling a query. A synthetic four-client test completed 240 requests with no HTTP errors, persisted all 240 records and measured 41.6 ms end-to-end p95. Records also survived restart. The comparison uses explicit cost assumptions, not a measured hosting bill. I propose reviewing the choice if p95 exceeds a 500 ms service budget under the same load; batch is suitable only if users can accept delayed answers.",
"The dashboard cannot establish answer correctness. A damaged decimal or wrong citation can accompany a fast response. The invoice guard addresses one failure, but paraphrase grounding remains 90%, and writing dates in words reduced first-result retrieval to 17.5%. I would need stronger evidence on independently worded questions before trusting consequential use. For a proposed office deployment, I assess the use as non-high-risk with direct-interaction transparency under Articles 6 and 50(1); using it for creditworthiness decisions would require reassessment against Annex III. The current local development prototype has a separate scope assessment.",
]
text='\n\n'.join(paragraphs)
words=len(text.split())
print('Reflection word count:',words)
assert 400<=words<=600
content={
 'title':'ARI3217 Reflective Diary Entry 1', 'author':'Nic Gauci',
 'subtitle':'Task 04 document assistant   Sessions 01 to 04   23 November 2026',
 'reflection':paragraphs,'word_count':words,
 'ai_disclosure':'I used Codex to explain the notebook, help implement and test the package, container and monitoring, research legal provisions, organise evidence and draft wording. I ran the guided notebook and commands and discussed the decisions recorded here. The service itself uses the given retrieval and rule reader, not an LLM.',
 'data_rows':[
 ['Lossy supplied CSV','Damaged punctuation and decimals','830/830 CSV invoice texts rejected; 830/830 PDF invoices pass.','Numeric answers may be corrupted.','Implemented decimal-format guard and six focused tests. Does not validate arithmetic.'],
 ['Shared order IDs','Several document types share an ID','809 orders have three types; 21 have two.','Wrong document can rank first.','Given type-routing rule retained. Dedicated routing coverage remains limited.'],
 ['Shortened stock names','Monthly reports truncate names','13 distinct monthly names do not match category names.','Exact-name matching can miss a product.','Consistency check covers matched rows only; name resolution remains future work.'],
 ['Additional coverage check','Card does not flag incomplete product-month coverage','1,162 observed combinations out of a 77 x 23 comparison grid; 609 unrepresented. Alice Mutton absent in all 9 December 2016 report texts.','Missing quantity cannot be treated as zero.','Service refuses absent exact product-month quantities. Missing-stock test passes. Grid does not prove records are erroneous.']],
 'service_rows':[
 ['Grounded answer score','ID 100%; paraphrase 90%; stock 100%','200 original questions; relevant-document labels retain known ambiguity.'],
 ['Fresh-copy result','Same scores and golden fingerprint','New pinned Mac environment; raw PDFs reread. Commit 3e4d946; before monitoring additions.'],
 ['Temporal replay','34/34 ID; 10/12 paraphrase; 9/9 stock','55 questions, Jan-May 2018 monthly snapshots; inferred document availability; retrospective.'],
 ['Container result','Same original family scores','Linux ARM64, Python 3.13.5. Same pipeline and preprocessing in build/service.'],
 ['Training / index build','0.738 s / 0.257 s','Monitored container run; excludes data loading and evaluation.'],
 ['Image size','236,482,369 bytes (236.5 MB)','Docker-reported image size; full identifier in monitoring-summary.json.'],
 ['Online p95','41.6 ms','Warm Ubuntu-host HTTP to Docker, including durable logging; excludes tunnel and cold start.'],
 ['Load and audit','240 requests; zero HTTP errors; 240 added rows','Four simulated staff, each one request/s, 60.2 s. HTTP success includes refusals.'],
 ['Restart persistence','4 records before and after restart','SQLite database in mounted storage; process metrics reset.']],
 'pattern_rows':[
 ['Capability','Online answer with citation (chosen)','Daily batch answers (alternative, not implemented)'],
 ['Latency budget','Proposed 500 ms; measured p95 41.6 ms at four clients','Up to 24 hours waiting plus job duration; no batch runtime measured'],
 ['Daily compute cost illustration','8 runtime hours x assumed EUR 0.05/hour = EUR 0.40/day','1 runtime hour x assumed EUR 0.05/hour = EUR 0.05/day'],
 ['Decision owner','Staff receive answers immediately; staff own consequential use','Staff review the scheduled report; staff own consequential use'],
 ['Failure behaviour','Refusal when supported information is absent; failed request if audit write fails','Proposed failed-job alert, retry and retain prior dated report; stale results must be identified'],
 ['Evidence and conclusion','240 requests in 60.2 s supports this tested interactive scenario','Batch could reduce runtime, but delays interrupt ad hoc office questions; no claim it fixes answer quality']],
 'cost_note':'Cost figures are an explicit comparison model, not a vendor quote or measured bill. The EUR 0.05/hour rate and 8-hour versus 1-hour schedules are assumptions. They exclude staffing, storage and network charges. Local prototype has no paid model API; electricity and hardware costs were not measured. The measured 60.2-second workload does not establish maximum capacity.',
 'classification':'Proposed office deployment: non-high-risk with direct-interaction transparency (Articles 6(1)-(2), Annex III and 50(1)); prospective provider: Nic Gauci if supplied under his own name; prospective deployer: the adopting finance/operations company (Articles 3(3)-(4)).',
 'legal_note':'This is a conditional educational assessment of ordinary invoice, delivery and stock lookup. It is not a safety component or an Annex III eligibility/creditworthiness use. The present local, pre-deployment development activity is assessed separately under Article 2(8). Whether this sparse-search/rule-reader implementation meets Article 3(1) must also be checked; the classification conservatively assumes the integrated pipeline is an AI system. A production interface should make its AI nature clear under Article 50(1), unless already obvious. There is no claim that an LLM is used. Repurposing outputs for natural-person creditworthiness would require a new Article 6/Annex III(5)(b) assessment.',
 'sources':[
 ['E1','Data checks','reports/data-checks.json; reports/invoice-format-check.json','3e4d946'],
 ['E2','Original and fresh-copy baseline','reports/baseline-results.json; reports/reproduction-results.json','3e4d946'],
 ['E3','Container and service checks','reports/monitored-baseline-results.json; reports/monitoring-summary.json','8f7127c'],
 ['E4','Load and persistence','reports/load-results.json; reports/persistence-check.json','8f7127c'],
 ['E5','Dashboard export','reports/dashboard-stats.json; reports/dashboard-panel.png','fbe979f'],
 ['E6','Forward-time replay','reports/forward-time-results.json','6800230']],
 'web_sources':[
 ['L1','Regulation (EU) 2024/1689, consolidated 27 July 2026; Article 2(8)','https://eur-lex.europa.eu/eli/reg/2024/1689/2026-07-27/eng'],
 ['L2','AI Act Service Desk, Article 3 definitions','https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-3'],
 ['L3','AI Act Service Desk, Article 6 and Annex III','https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-6'],
 ['L4','AI Act Service Desk, Annex III','https://ai-act-service-desk.ec.europa.eu/en/ai-act/annex-3'],
 ['L5','AI Act Service Desk, Article 50(1)','https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-50']],
 'review_notes':['Review the first-person reflection and proposed 500 ms threshold before submission.','Current wording is a draft for your review; avoid claiming independent authorship of assisted implementation.','Record the presentation in your own voice and confirm the VLE cutoff time and upload location.']}
(r/'output/entry-1/content.json').write_text(json.dumps(content,indent=2)+'\n')
(r/'output/entry-1/reflection.txt').write_text(text+'\n\nAI assistance disclosure\n'+content['ai_disclosure']+'\n')
