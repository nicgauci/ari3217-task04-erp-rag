// Build output/entry-3 slides. Copy to tmp/entry-3/ (node_modules symlink) and run from the course folder.
import fs from 'node:fs/promises';
import path from 'node:path';
import {Presentation,PresentationFile} from '@oai/artifact-tool';
const root=path.resolve('ARI3217-Task04'), out=path.join(root,'output/entry-3'), tmp=path.join(root,'tmp/entry-3');
const c=JSON.parse(await fs.readFile(path.join(root,'docs/entry-3-authoring/content.json'),'utf8'));
const p=Presentation.create({slideSize:{width:1280,height:720}});
const ink='#172b3a', muted='#526574', blue='#176778', red='#a33a2c';
function text(s,t,x,y,w,h,size=22,bold=false,color=ink){const b=s.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});b.text=t;b.text.style={fontFamily:'Arial',fontSize:`${size}pt`,bold,color};return b;}
function slide(title,source){const s=p.slides.add();s.background.fill='#ffffff';text(s,title,55,35,1170,88,32,true);text(s,source,55,665,1120,36,12,false,muted);text(s,String(p.slides.items.length),1190,665,35,30,12,false,muted);return s;}
function table(s,values,y,height,widths,size=17){const t=s.tables.add({rows:values.length,columns:values[0].length,left:55,top:y,width:1170,height,values,columnWidths:widths});t.borders.assign({fill:'#cbd5db',width:1});for(let r=0;r<values.length;r++)for(let k=0;k<values[0].length;k++){const cell=t.getCell(r,k);cell.fill=r===0?'#e7f0f3':(r%2?'#ffffff':'#f4f6f7');cell.text.style={fontFamily:'Arial',fontSize:`${size}pt`,color:ink,bold:r===0};}return t;}
const notes=[];
function note(s,t){s.speakerNotes.text=t;notes.push({slide:notes.length+1,title:s.shapes.items[0].text.toString(),text:t});}

const cmp=Object.fromEntries(c.comparison_rows.map(r=>[r[0],r]));
let s=slide('The knowledge layer and its contribution','ARI3217 • Entry 3 • Task 04 • Sessions 07–09');
text(s,'Does a knowledge graph earn its place\nin my document assistant?',65,180,1130,180,42,true);
text(s,'Nic Gauci\nReflective Diary 3\nRDF graph · SHACL in CI · kg-v1.0 and kg-v1.1 · frozen 2018 holdout',65,420,1130,160,24);
note(s,"My assistant answers questions about invoices, shipping orders and stock reports. In this entry I asked whether adding a knowledge graph really helps it, or whether something simpler would do.");

s=slide('1  I expected name aliases to help. They did not.','Baseline stock misses on the frozen holdout, run '+cmp['Baseline: given pipeline'][1].slice(0,8)+'. reports/entry3-comparison-kg-v1.1.json.');
text(s,'0 of 19',65,150,400,100,54,true,red);
text(s,'stock misses involved one of the 13 cut-off product names.',470,165,740,80,25);
text(s,'19 of 19',65,300,400,100,54,true,blue);
text(s,'opened the Produce report instead of the product’s own category report.',470,315,740,80,25);
text(s,'So the useful fact is product → category, not a list of aliases.',65,465,1140,50,25,true);
text(s,'Correction to Entry 2: I blamed busier reports. The reader refused because it was given the wrong report.',65,545,1140,70,20,false,muted);
note(s,"The notebook lists thirteen product names that get cut off in the monthly report, so I expected aliases to be the useful knowledge. Then I looked at the nineteen stock questions the baseline misses. None of them has a cut-off name. In every one, the search opened the Produce report, which is the wrong category. That also corrects my Entry 2 explanation.");

s=slide('2  A competency question exposed a schema mistake','kg/schema.ttl · kg/competency.yaml · tests/test_knowledge.py · ADR-0004.');
const img=await fs.readFile(path.join(root,'reports/figures/kg-schema.png'));
s.images.add({blob:new Uint8Array(img),contentType:'image/png',alt:'Knowledge schema with seven classes',position:{left:50,top:125,width:690,height:430},fit:'contain'});
text(s,'“covers” is not “lists”',770,140,450,50,25,true,red);
text(s,'The March 2018 condiments report covers the category but has no row for the sauce I asked about.',770,195,450,120,19);
text(s,'CQ1  Orders shipped to Germany: 15\nCQ2  Reports for the cut-off name: 3\nCQ3  Unshipped seafood orders: 7',770,350,460,150,19);
text(s,'Expected answers come from the document text, not the graph. All three match.',65,585,1140,50,20,true,blue);
note(s,"I wrote three questions the graph must answer and worked out the answers from the document text first. That caught a mistake. My graph said the March condiments report showed the stock of one sauce, because the report covers that category. But the product has no row there. So I added a separate relationship, lists. Now all three answers match.");

s=slide('3  The graph fixed all 30 misses. So did a simple rule.','Grounded exact match, 1,343 questions, one document opened. Runs '+['Baseline: given pipeline','Knowledge-informed: both links','Control: string rule, no graph'].map(k=>cmp[k][1].slice(0,8)).join(', ')+'.');
const short={'Baseline: given pipeline':'Baseline','Knowledge-informed: both links':'Knowledge graph','Control: string rule, no graph':'String rule, no graph'};
table(s,[['Approach','id lookup','paraphrase','stock lookup','Fixed / broken'],...Object.keys(short).map(k=>[short[k],cmp[k][2].slice(0,5),cmp[k][3].slice(0,5),cmp[k][4].slice(0,5),cmp[k][6]])],135,240,[370,190,200,200,210],20);
text(s,'99.7%',65,420,300,90,50,true,red);
text(s,'of stock questions reach a right report with the baseline\nunchanged, once they are worded differently.',370,430,850,90,22);
text(s,'The gain is mostly about the template’s wording. I cannot credit it to RDF.',65,565,1140,50,23,true,blue);
note(s,"On the same questions, with one document opened each time, the graph fixed all thirty misses and broke nothing. That looked like a success. But a simple string rule with no graph fixed the same thirty. And when I only reworded the stock questions, the unchanged baseline found a right report almost every time. So the gain comes mostly from the wording of the template, and I can't credit it to the graph.");

s=slide('4  What justified it: showing that a document is missing','kg/competency.yaml (CQ3) · ADR-0004.');
table(s,[['Option','Lookups','Counts and missing documents','Checks on hand edits'],['String rule','30 of 30 fixed','Cannot answer','None'],['Tables + alias list','Not measured','Can answer all three questions','I would have to write them'],['RDF + SHACL (chosen)','30 of 30 fixed','Answers all three questions','Shapes, tests, fingerprint']],140,280,[290,230,360,290],18);
text(s,'7 seafood orders have an invoice but no shipping order.',65,465,1140,50,27,true,blue);
text(s,'No top-ranked document can show that another one is missing.\nTables could still do it, so my case for RDF is maintenance, not accuracy.',65,530,1140,90,21);
note(s,"What justified the layer was my third question: which seafood orders have an invoice but no shipping order. There are seven. Search can't answer that, because no document says that another one is missing. Parsed tables could, though. So I kept RDF for a different reason: a person edits this knowledge, and I want those edits checked.");

s=slide('5  SHACL stopped an ambiguous name, not a wrong fact','CI runs and pull request: see diary Table 4. Wrong-fact check: run '+c.limits_run.slice(0,8)+'.');
table(s,[['Change','SHACL','Effect'],['“Queso” added to two cheeses (and two similar names)','6 violations, CI fails','Blocked'],['“Cabrales” and “Manchego” instead','Passes','Released as kg-v1.1'],['Chai moved to Condiments','0 violations','All 5 Chai questions refused']],140,280,[540,310,320],19);
text(s,'SHACL checks that knowledge is well formed, not that it is true.',65,470,1140,50,25,true,red);
text(s,'A person still has to compare a changed fact with its source document.',65,540,1140,50,21);
note(s,"I tested that with short names staff might use. Queso fits two different cheeses, so SHACL rejected it and CI failed. Cabrales and Manchego each fit one product, so they passed. But SHACL only checks the form. When I moved Chai into Condiments on purpose, it reported nothing, and all five Chai questions were refused.");

s=slide('6  A release can be restored exactly','reports/kg-rollback.json · scripts/restore_knowledge.py.');
table(s,[['Release','Graph SHA-256','Holdout scores'],['kg-v1.0',c.release_rows[0][2].slice(0,16)+'…','1.000 / 1.000 / 1.000'],['kg-v1.1',c.release_rows[1][2].slice(0,16)+'…','1.000 / 1.000 / 1.000'],['Restored kg-v1.0',c.release_rows[2][2].slice(0,16)+'…','Same fingerprint']],135,230,[320,470,380],19);
table(s,[['What changed','Rebuild','Retest'],['Reference file','Graph','Shapes, questions, comparison'],['New documents','Graph and search index','Same, plus the gate; CI fails if the two differ']],395,150,[320,370,480],18);
text(s,'I would drop RDF if real edits show no fault a unique-name check would miss.',65,585,1140,45,21,true,blue);
note(s,"Each release has a fingerprint. I restored version 1.0 from its tag and got exactly the same one back. If the reference file changes, I rebuild the graph and rerun the checks. If new documents arrive, the search index must be rebuilt too, and CI fails if they don't match. I'd drop RDF for a table if a term of real edits gave no fault that a simple unique-name check would miss.");

s=slide('Evidence','MLflow experiment entry3-knowledge-layer (mlflow.db). Full run IDs and links are in the diary.');
table(s,[['Evidence','Path','Commit'],...c.sources.map(r=>[r[1],r[2].split(' (http')[0],r[3]])],130,380,[340,690,140],16);
text(s,'AI assistance: Claude helped me start, draft and get unstuck, and wrote and tested the code. See diary.',65,580,1140,40,16,false,muted);
note(s,"Every number traces to an MLflow run and a commit listed in the diary.");

await fs.writeFile(path.join(tmp,'speaker-notes.json'),JSON.stringify(notes,null,2));
await fs.writeFile(path.join(out,'Recording-guide.txt'),'RECORDING GUIDE, ENTRY 3: REVIEW AND USE YOUR OWN VOICE\nTarget: under 5 minutes. \n'+notes.map(n=>`SLIDE ${n.slide}\n${n.text}`).join('\n\n')+'\n\nBefore submission: rephrase anything that does not sound like you, record in your own voice, keep it under 5:00, and explain the reasons rather than reading the numbers off the slides.\n');
await(await PresentationFile.exportPptx(p)).save(path.join(out,'ARI3217-Entry-3-slides.pptx'));
console.log('saved slides');
