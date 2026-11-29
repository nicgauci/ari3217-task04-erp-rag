from pathlib import Path
import json,textwrap
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image,ImageDraw,ImageFont

r=Path('ARI3217-Task04');o=r/'output/entry-1';c=json.loads((r/'docs/entry-1-authoring/content.json').read_text())
# Engineering diagram: explicit layers and hosting relationships, not decoration.
w,h=1600,840
im=Image.new('RGB',(w,h),'white');d=ImageDraw.Draw(im)
fontpath='/System/Library/Fonts/Supplemental/Arial.ttf'
boldpath='/System/Library/Fonts/Supplemental/Arial Bold.ttf'
font=ImageFont.truetype(fontpath,23);bold=ImageFont.truetype(boldpath,25);small=ImageFont.truetype(fontpath,20)
rows=[('BUSINESS',['Finance and operations staff','Automatic answer with source','Staff own consequential use']),('APPLICATION',['FastAPI question endpoint','erp_rag retrieval and reader','Dashboard and metrics endpoint']),('DATA',['PDFs and extracted text cache','Parsed tables and search index','SQLite prediction log database']),('TECHNOLOGY',['Mac browser and SSH tunnel','VirtualBox Ubuntu ARM64 VM','Docker and mounted storage'])]
for idx,(label,nodes) in enumerate(rows):
 y=25+idx*180
 d.rounded_rectangle((15,y,1585,y+148),radius=10,fill='#f1f4f6',outline='#ccd6dc',width=2)
 d.text((35,y+12),label,font=bold,fill='#172b3a')
 for j,text in enumerate(nodes):
  x=35+j*515
  d.rectangle((x,y+58,x+490,y+126),fill='white',outline='#aebfc9',width=2)
  wrapped=textwrap.wrap(text,width=33)
  for k,line in enumerate(wrapped):d.text((x+14,y+68+k*26),line,font=font,fill='#172b3a')
 if idx<3:
  d.line((800,y+149,800,y+177),fill='#526574',width=3)
  d.polygon([(792,y+169),(808,y+169),(800,y+179)],fill='#526574')
d.text((25,765),'Flow: staff question -> API -> package -> indexed documents -> answer and source.',font=small,fill='#526574')
d.text((25,800),'The container hosts the application; mounted storage preserves data and the prediction database.',font=small,fill='#526574')
im.save(o/'architecture.png')

doc=Document();sec=doc.sections[0]
sec.page_height=Inches(11.69);sec.page_width=Inches(8.27)
sec.top_margin=sec.bottom_margin=Inches(.65)
sec.left_margin=sec.right_margin=Inches(.7)
styles=doc.styles
for style in ['Normal','Body Text']:
 styles[style].font.name='Arial';styles[style].font.size=Pt(10.5)
 styles[style].paragraph_format.space_after=Pt(7)
 styles[style].paragraph_format.line_spacing=1.08
for style,size in [('Title',18),('Heading 1',14),('Heading 2',11)]:
 styles[style].font.name='Arial';styles[style].font.size=Pt(size);styles[style].font.color.rgb=RGBColor(0,0,0)
 styles[style].paragraph_format.space_before=Pt(10);styles[style].paragraph_format.space_after=Pt(7)
footer=sec.footer.paragraphs[0];footer.alignment=2
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');footer._p.append(fld)

def para(s,style=None):return doc.add_paragraph(s,style)
def heading(s):doc.add_heading(s,1)
def table(headers,rows,widths,size=8.5):
 t=doc.add_table(rows=1,cols=len(headers));t.style='Table Grid';t.autofit=False
 for cell,width in zip(t.rows[0].cells,widths):cell.width=Inches(width)
 for cell,title in zip(t.rows[0].cells,headers):cell.text=title
 for row in rows:
  cells=t.add_row().cells
  for cell,value,width in zip(cells,row,widths):cell.text=str(value);cell.width=Inches(width)
 for index,row in enumerate(t.rows):
  for cell in row.cells:
   for p in cell.paragraphs:
    p.paragraph_format.space_after=Pt(3);p.paragraph_format.space_before=Pt(3);p.paragraph_format.line_spacing=1.02
    for run in p.runs:run.font.name='Arial';run.font.size=Pt(size);run.bold=index==0
  if index==0:
   pr=row._tr.get_or_add_trPr();pr.append(OxmlElement('w:tblHeader'))
  pr=row._tr.get_or_add_trPr();pr.append(OxmlElement('w:cantSplit'))
 return t

doc.add_paragraph(c['title'],'Title');para(c['author']+'   '+c['subtitle'])
word_count=len((' '.join(c['reflection'])+' '+c['ai_disclosure']).split())
para(f'Reflection and AI disclosure: {word_count} words. Tables, figures and references excluded.')
for text in c['reflection']:para(text)
para('AI assistance disclosure','Heading 2');para(c['ai_disclosure'])

doc.add_page_break();heading('Evidence tables')
para('Table 1 Data checks','Heading 2')
table(['Quirk','Card claim','Measured finding','Consequence','Guard or limitation'],c['data_rows'],[.8,.95,1.75,1.1,2.27],8.3)
para('Table 2 Model and service results','Heading 2')
table(['Measure','Result','Scope'],c['service_rows'],[1.4,2.0,3.47],8.3)

doc.add_page_break();heading('Monitoring and enterprise architecture')
para('Figure 1 Dashboard panel exported from the measured values','Heading 2')
doc.add_picture(str(r/'reports/dashboard-panel.png'),width=Inches(6.7))
para('The panel is an export of recorded dashboard values, not a browser screenshot. Its 34.5 ms server-handler p95 differs from the 41.6 ms end-to-end load-test p95.')
para('Figure 2 Four enterprise architecture layers','Heading 2')
doc.add_picture(str(o/'architecture.png'),width=Inches(6.7))
para('Automatic display is implemented. Staff responsibility for consequential use is the intended office workflow; no business-record changes or approval engine are implemented.')

doc.add_page_break();heading('Capability choice and classification')
para('Table 3 Online and batch capability patterns','Heading 2')
table(['Dimension','Chosen option','Alternative'],c['pattern_rows'],[1.25,2.81,2.81],9)
para(c['cost_note'])
para('Table 4 Evidence that would change my decision','Heading 2')
table(['Signal','Measured now','Proposed trigger','What I would do'],c['change_mind_rows'],[1.15,1.85,1.95,1.92],8.6)
para('The triggers are my proposed review points, not measured limits. The usage-pattern trigger needs real user logs, which this prototype does not yet have.')
para('Classification','Heading 2');para(c['classification'])
para(c['legal_note'])
para('Conclusion','Heading 2');para('Online answers suit the measured interactive scenario. A daily batch saves about EUR 0.35/day under the assumed rate, which only matters if delayed answers are acceptable. The 500 ms and 80% triggers in Table 4 are proposed review points, not measured limits or agreed service commitments.')

heading('Evidence and references')
para('Every measurement is traceable to the reports below and the stated implementation snapshot. Fresh-copy evidence was recorded in commit eee0706 and monitored evidence in fbe979f. Source changes after those snapshots do not retroactively alter recorded results.')
table(['Ref','Evidence','Local report path','Commit'],c['sources']+[['E7','Walkthrough including 19 versus 2 count example','notebooks/04_erp_document_rag.working.ipynb','3e4d946']], [.4,1.45,4.1,.92],8.6)
para('Legal sources checked on 20 November 2026','Heading 2')
for label,title,url in c['web_sources']:
 p=para(f'{label}  {title}\n{url}')
 for run in p.runs:run.font.size=Pt(9)
para('Evaluation limits','Heading 2');para('The baseline classifier keeps its supplied random split. The monthly replay assesses retrieval using inferred document availability, not an untouched prospective holdout. The batch alternative is a comparison, not a deployed job. VM wall timestamps were not synchronized; performance uses monotonic timing. No live production access control or automated business decisions are claimed.')
for border in list(doc.styles.element.iter(qn('w:pBdr'))) + list(doc.element.iter(qn('w:pBdr'))):
    border.getparent().remove(border)
path=o/'ARI3217-Entry-1.docx';doc.save(path)
print('Saved',path,'words including disclosure',word_count)
assert 400<=word_count<=600
