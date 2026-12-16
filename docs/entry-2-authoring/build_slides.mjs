// Build output/entry-2 slides. Copy to tmp/entry-2/ (node_modules symlink) and run from the course folder.
import fs from 'node:fs/promises';
import path from 'node:path';
import {Presentation,PresentationFile} from '@oai/artifact-tool';
const root=path.resolve('ARI3217-Task04'), out=path.join(root,'output/entry-2'), tmp=path.join(root,'tmp/entry-2');
const c=JSON.parse(await fs.readFile(path.join(root,'docs/entry-2-authoring/content.json'),'utf8'));
const p=Presentation.create({slideSize:{width:1280,height:720}});
const ink='#172b3a', muted='#526574', blue='#176778', red='#a33a2c';
function text(s,t,x,y,w,h,size=22,bold=false,color=ink){const b=s.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});b.text=t;b.text.style={fontFamily:'Arial',fontSize:`${size}pt`,bold,color};return b;}
function slide(title,source){const s=p.slides.add();s.background.fill='#ffffff';text(s,title,55,35,1170,88,32,true);text(s,source,55,665,1120,36,12,false,muted);text(s,String(p.slides.items.length),1190,665,35,30,12,false,muted);return s;}
function table(s,values,y,height,widths,size=17){const t=s.tables.add({rows:values.length,columns:values[0].length,left:55,top:y,width:1170,height,values,columnWidths:widths});t.borders.assign({fill:'#cbd5db',width:1});for(let r=0;r<values.length;r++)for(let k=0;k<values[0].length;k++){const cell=t.getCell(r,k);cell.fill=r===0?'#e7f0f3':(r%2?'#ffffff':'#f4f6f7');cell.text.style={fontFamily:'Arial',fontSize:`${size}pt`,color:ink,bold:r===0};}return t;}
const notes=[];
function note(s,t){s.speakerNotes.text=t;notes.push({slide:notes.length+1,title:s.shapes.items[0].text.toString(),text:t});}

let s=slide('The honest gate and the registered model','ARI3217 • Entry 2 • Task 04 • Sessions 05–06');
text(s,'Do the Entry 1 scores survive\nlater documents and a real gate?',65,180,1130,180,42,true);
text(s,'Nic Gauci\nReflective Diary 2\nFrozen 2018 holdout · CI gate on every push · MLflow registry · drift plan',65,420,1130,160,24);
note(s,"In Entry 1 the assistant ran as a service. Here I asked whether its scores hold on later documents it has not seen, behind a gate on every push, with a registry I can roll back.");

s=slide('1  The forward gap was small: keys do not age','Grounded exact match, 95% bootstrap intervals. MLflow runs 62bf57a4 (random) and 318f7d93 (forward). Holdout SHA-256 be63e930.');
table(s,[['Split','id lookup','paraphrase','stock lookup'],['Random 30% of questions, full index','1.000','0.972 [0.947, 0.988]','0.962 [0.941, 0.982]'],['Forward: frozen 2018 holdout, no future documents','1.000','0.958 [0.932, 0.981]','0.935 [0.905, 0.963]']],135,215,[480,180,255,255]);
text(s,'Gap under 3 points: an order id or ISO date is a key, and the templates never change.',65,380,1140,50,22,true,blue);
text(s,'Not leakage: 2018 questions also score lower on the full index (stock 0.932).\nBusier 2018 months list 60–66 product rows instead of about 50 → more refusals.',65,465,1140,100,21);
text(s,'Holdout: 1,343 questions from 2018-01-01 (785 id · 264 paraphrase · 294 stock).',65,575,1140,45,19,false,muted);
note(s,"I froze every question from January 2018 onwards, before choosing any metric. I expected a clear drop forward in time, because the course warns about it, but it was under three points and the intervals overlap. An order id or ISO date works as a key, and the templates never change. The stock dip is not leakage: busier months have more products per report, so more refusals.");

s=slide('2  Only grounded exact match catches a wrong source','Holdout, id / paraphrase / stock. Runs 318f7d93, 7cf749a8 (hybrid), 810ea192 (BM25 raw). Stale-index check: reports/stale-index-check.json.');
table(s,[['Metric','Given pipeline','Hybrid candidate','What it would let through'],['Grounded exact match ✓','1.000 / 0.958 / 0.935','0.218 / 0.958 / 0.789','Blocks the hybrid candidate'],['Exact match ✗','1.000 / 0.977 / 0.935','0.218 / 0.977 / 0.820','Right answer from the wrong document'],['Recall@5 ✗','1.000 / 1.000 / 1.000','1.000 / 1.000 / 1.000','Passes the hybrid candidate']],135,290,[330,280,280,280]);
text(s,'294 / 294',65,445,330,80,44,true,red);
text(s,'stock answers "correct" on an index that stopped in December 2017.\nAll 77 products show the same stock every month, so only the citation proves the month.',400,445,820,110,19);
text(s,'Weak spot: plain BM25 scores 0.943 on paraphrases, and with dates in words both fall to ~0.15.',65,600,1140,45,18,false,muted);
note(s,"Choosing the metric taught me the most. Recall at five gave the hybrid retriever a perfect score, though it gets only 22 percent of id answers right. Exact match was worse: on an index that stopped in December 2017, every 2018 stock answer looked right, because each product shows the same stock every month. Only checking the citation exposes that. The weak spot is paraphrases, where plain BM25 is just as good.");

s=slide('3  The gate blocked a change that sounded good','config/gate.yaml · ADR-0002 · .github/workflows/ci.yml');
text(s,'make ci  =  lint  →  tests  →  data validation  →  gate',65,135,1140,50,26,true,blue);
table(s,[['Family','Given [95% CI]','Baselines (BM25 raw / constant)','Floor'],['id lookup','1.000 [1.000, 1.000]','0.010 / 0.157','0.95'],['paraphrase','0.958 [0.932, 0.981]','0.943 / 0.428','0.90'],['stock lookup','0.935 [0.905, 0.963]','0.813 / 0.075','0.88'],['date in words','0.152 [0.114, 0.197]','0.148 / –','0.10']],205,290,[260,320,420,170]);
text(s,'Floor = holdout score − 0.05, below each lower bound, so noise does not trip it.',65,510,1140,40,20,true);
text(s,'Hybrid retriever FAILED at the gate (id 0.218, stock 0.796): run 49783610721, commit b722466.\nReverted, floors unchanged → passing run 49783950289, commit 95f8732.',65,560,1140,80,19,false,red);
note(s,"make ci runs lint, tests, data validation and the gate, in that order, on every push. Each floor is the holdout score minus 0.05, below the lower bound, so noise does not trip it. I wanted to see whether the gate would stop a change that sounds like an improvement, so I tried hybrid search. Paraphrases did not change, but id and stock fell, and CI failed at the gate. I reverted rather than lower the floors.");

s=slide('4  Every run tracked; champion can roll back','MLflow experiment entry2-honest-gate (mlflow.db). reports/entry2-runs.json; reports/registry-history.json; ADR-0003.');
table(s,[['MLflow run','Split / retriever','Registered'],['62bf57a4','random 30%, given','–'],['318f7d93','forward holdout, given','v1 (index to 2017-12-31)'],['810ea192 · 94824d03 · 7cf749a8','forward: BM25 raw · no routing · hybrid','–'],['ecbbf0df','refresh, index to 2018-05-31','v2']],135,300,[420,450,300],16);
text(s,'champion:  v1  →  v2  →  v1 (rollback drill)',65,465,1140,50,28,true,blue);
text(s,'Every run logs parameters, metrics with intervals, Git commit, data and holdout SHA-256.\nPromote: model owner only, after a passing CI run. Roll back: engineer on call, no approval.',65,535,1140,90,20);
note(s,"Every run logs parameters, metrics, the commit and the data and holdout fingerprints. Version one is the model as of January 2018, version two has a refreshed index. I moved champion from one to two and rolled back. Only I may promote, after a passing CI run; the engineer on call may roll back without asking.");

s=slide('5  Drift and the metric did not move together','Monthly forward backtest, run f9e855e4. reports/drift-summary.json. PSI reference: Jul 2016–Jun 2017.');
const img=await fs.readFile(path.join(root,'reports/figures/drift-vs-metric.png'));
s.images.add({blob:new Uint8Array(img),contentType:'image/png',alt:'Monthly PSI and grounded exact match on one time axis',position:{left:55,top:120,width:820,height:530},fit:'contain'});
text(s,'No.',900,140,330,70,40,true,red);
text(s,'Shipper PSI stayed < 0.25 in every month with ≥ 30 orders, while stock fell to 0.879 (Mar 2018).',900,215,330,170,19);
text(s,'Country PSI > 0.25 in all 23 months: noise from ~30 orders over 21 countries.',900,395,330,120,18);
text(s,'All 32 stock misses were refusals.',900,530,330,80,19,true,blue);
note(s,"Drift and the metric did not move together. Shipper PSI stayed under 0.25 in every full month while stock fell to 0.879 in March 2018. Country PSI alarmed every month, which is just noise from small samples, so I dropped it. What did move with the metric was refusals: every stock miss was one.");

s=slide('6  Refusals raise the alarm; a stale index is silent','reports/stale-index-check.json; ADR-0003.');
table(s,[['Policy','Proposed rule'],['Input-drift alert','Shipper-mix PSI > 0.25, in months with ≥ 30 orders'],['Metric alert (no labels)','Stock refusal share > 0.10 in a month (fired Jul 2017, Feb and Mar 2018)'],['Retraining trigger','Rebuild the index monthly and re-gate; method review if refusals > 0.10 for two months']],135,250,[330,840]);
text(s,'98.6%',65,420,300,90,50,true,red);
text(s,'of 2018 questions still got an answer from an index that was not refreshed:\nwrong, but with a citation. Refusal monitoring would not see it.',370,430,850,100,21);
text(s,'So the index is rebuilt monthly and re-gated before promotion.',65,560,1140,50,22,true,blue);
note(s,"So I alert on a stock refusal share above 0.10, which needs no labels, and rebuild the index monthly before re-gating. But a stale index still answered 98.6 percent of 2018 questions, wrongly, with a citation. If a labelled sample ever fell below a floor while refusals stayed low, I would stop trusting refusals as the alert.");

s=slide('7  Peer review: passing CI is not accountability','docs/model-card.md, attached to erp-doc-assistant v1 (version description and run artifact).');
text(s,'One card, three readers',65,135,1140,50,26,true,blue);
table(s,[['Reader','What the card gives them'],['Manager','One-line scope: single-fact lookups with a source; not counts or decisions about people'],['Regulator','Data provenance and fingerprints, intended use, limits, who may promote'],['Engineer on call','Alerts, and rollback commands that need no approval']],195,260,[300,870]);
text(s,'Peer review: the regulator was served worst. CI is not accountability.\nChange: a governance section naming who approves each kind of change.',65,480,1140,80,21,true,red);
text(s,'Card v1.1 covers intended use, data, metrics, limitations, monitoring, governance and rollback.',65,580,1140,45,19,false,muted);
note(s,"My reviewer said the card served the regulator worst: it named me as owner, but not who approves changes. I had treated a passing CI run as approval, and it is not, so the card now says who approves each kind of change.");

s=slide('Evidence','Every number traces to an MLflow run in mlflow.db and to the commits below.');
table(s,[['Evidence','Path','Commit'],...c.sources.map(r=>[r[1],r[2],r[3]])],125,430,[330,700,140],14);
text(s,'AI assistance: Claude helped write and test the scripts and edit wording. See diary.',65,615,1140,40,16,false,muted);
note(s,"Every number here traces to an MLflow run and a commit listed in the diary.");

await fs.writeFile(path.join(tmp,'speaker-notes.json'),JSON.stringify(notes,null,2));
await fs.writeFile(path.join(out,'Recording-guide.txt'),'RECORDING GUIDE, ENTRY 2: REVIEW AND USE YOUR OWN VOICE\nTarget: under 5 minutes. \n'+notes.map(n=>`SLIDE ${n.slide}\n${n.text}`).join('\n\n')+'\n\nBefore submission: rephrase anything that does not sound like you, record in your own voice, keep it under 5:00, and explain the reasons rather than reading the numbers off the slides.\n');
await(await PresentationFile.exportPptx(p)).save(path.join(out,'ARI3217-Entry-2-slides.pptx'));
console.log('saved slides');
