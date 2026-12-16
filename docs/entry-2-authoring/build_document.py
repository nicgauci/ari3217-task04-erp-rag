"""Build output/entry-2/ARI3217-Entry-2.docx from content.json and the committed reports.
Run from the parent course folder (root path is relative), with the runtime Python that has python-docx."""
from pathlib import Path
import json
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

r = Path('ARI3217-Task04'); o = r / 'output/entry-2'; o.mkdir(parents=True, exist_ok=True)
c = json.loads((r / 'docs/entry-2-authoring/content.json').read_text())

doc = Document(); sec = doc.sections[0]
sec.page_height = Inches(11.69); sec.page_width = Inches(8.27)
sec.top_margin = sec.bottom_margin = Inches(.65)
sec.left_margin = sec.right_margin = Inches(.7)
styles = doc.styles
for style in ['Normal', 'Body Text']:
    styles[style].font.name = 'Arial'; styles[style].font.size = Pt(10.5)
    styles[style].paragraph_format.space_after = Pt(7); styles[style].paragraph_format.line_spacing = 1.08
for style, size in [('Title', 18), ('Heading 1', 14), ('Heading 2', 11)]:
    styles[style].font.name = 'Arial'; styles[style].font.size = Pt(size); styles[style].font.color.rgb = RGBColor(0, 0, 0)
    styles[style].paragraph_format.space_before = Pt(10); styles[style].paragraph_format.space_after = Pt(7)
footer = sec.footer.paragraphs[0]; footer.alignment = 2
fld = OxmlElement('w:fldSimple'); fld.set(qn('w:instr'), 'PAGE'); footer._p.append(fld)


def para(s, style=None):
    return doc.add_paragraph(s, style)


def heading(s):
    doc.add_heading(s, 1)


def table(headers, rows, widths, size=8.5):
    t = doc.add_table(rows=1, cols=len(headers)); t.style = 'Table Grid'; t.autofit = False
    for cell, title in zip(t.rows[0].cells, headers):
        cell.text = title
    for row in rows:
        cells = t.add_row().cells
        for cell, value in zip(cells, row):
            cell.text = str(value)
    for index, row in enumerate(t.rows):
        for cell, width in zip(row.cells, widths):
            cell.width = Inches(width)
            for p in cell.paragraphs:
                p.paragraph_format.space_after = Pt(3); p.paragraph_format.space_before = Pt(3); p.paragraph_format.line_spacing = 1.02
                for run in p.runs:
                    run.font.name = 'Arial'; run.font.size = Pt(size); run.bold = index == 0
        pr = row._tr.get_or_add_trPr(); pr.append(OxmlElement('w:cantSplit'))
        if index == 0:
            pr.append(OxmlElement('w:tblHeader'))
    return t


doc.add_paragraph(c['title'], 'Title'); para(c['author'] + '   ' + c['subtitle'])
word_count = len((' '.join(c['reflection']) + ' ' + c['ai_disclosure']).split())
para(f'Reflection and AI disclosure: {word_count} words. Tables, figures and references excluded.')
for text in c['reflection']:
    para(text)
para('AI assistance disclosure', 'Heading 2'); para(c['ai_disclosure'])

doc.add_page_break(); heading('Evidence')
para('Table 1 Splits: grounded exact match, 95% bootstrap intervals (MLflow experiment entry2-honest-gate)', 'Heading 2')
table(['Split', 'MLflow run ID', 'id lookup', 'paraphrase', 'stock lookup', 'Type classifier'], c['split_rows'], [1.85, 1.55, .6, 1.0, 1.0, .87], 8)
para('Table 2 Gate metrics compared on the holdout (id / paraphrase / stock)', 'Heading 2')
table(['Metric', 'Given pipeline', 'Hybrid candidate', 'BM25 raw baseline', 'What it would let through'], c['metric_rows'], [1.45, 1.35, 1.35, 1.35, 1.37], 8.3)
para('Table 3 Gate: grounded exact match per family on the frozen holdout', 'Heading 2')
table(['Family', 'Given pipeline [95% CI]', 'Baselines', 'Floor'], c['gate_rows'], [1.6, 1.9, 2.5, .87], 8.6)
para('Floor = holdout score minus 0.05, rounded down (config/gate.yaml, ADR-0002). The constant baseline answers with the most common pre-2018 answer for each field.')
para('Failing CI run: ' + c['ci_links']['failing'])
para('Passing CI run: ' + c['ci_links']['passing'])

doc.add_page_break(); heading('Drift and policy')
para('Figure 1 Input drift and the model metric per month on one time axis (run f9e855e4)', 'Heading 2')
doc.add_picture(str(r / 'reports/figures/drift-vs-metric.png'), width=Inches(6.85))
para('Each month is scored on an index of documents available by that month end. PSI reference window: July 2016 to June 2017. Circled points are months with fewer than 30 orders. Bars: share of stock questions refused.')
para('Table 4 Monitoring policy', 'Heading 2')
table(['Item', 'Proposed rule', 'Evidence behind it'], c['policy_rows'], [1.3, 2.75, 2.82], 8.6)

para('Table 5 Model card and registry', 'Heading 2')
table(['Item', 'Detail'], c['model_card_rows'], [1.5, 5.37], 8.6)

heading('Evidence and references')
para('Every number traces to an MLflow run in mlflow.db (experiment entry2-honest-gate) and to the commits below. Data SHA-256 62571809; holdout SHA-256 be63e930 (full values in config/config.yaml).')
table(['Ref', 'Evidence', 'Path', 'Commit'], c['sources'], [.4, 1.75, 3.8, .92], 8.6)
para('Evaluation limits', 'Heading 2')
para('Document availability dates are inferred from printed dates, not recorded publication times. The holdout window was chosen after Entry 1, but it was frozen before the gate metric and floors were chosen, and the model has not been changed. The data is synthetic, with one template per document type. Retrieval near-ties order differently on Apple ARM and Linux x86: one of 40 date-in-words questions (0.175 Mac, 0.200 CI) and about two of 294 hybrid stock questions (0.789 Mac, 0.796 CI); gate results are the same on both. Questions come from the notebook templates, so they speak the template language (Trap 4); only the date-in-words family tests rewording.')
for border in list(doc.styles.element.iter(qn('w:pBdr'))) + list(doc.element.iter(qn('w:pBdr'))):
    border.getparent().remove(border)
path = o / 'ARI3217-Entry-2.docx'; doc.save(path)
print('Saved', path, 'words including disclosure', word_count)
assert 400 <= word_count <= 600
