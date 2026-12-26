"""Build output/entry-3/ARI3217-Entry-3.docx from content.json and the committed reports.
Run from the parent course folder (root path is relative), with the runtime Python that has python-docx."""
from pathlib import Path
import json
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

r = Path('ARI3217-Task04'); o = r / 'output/entry-3'; o.mkdir(parents=True, exist_ok=True)
c = json.loads((r / 'docs/entry-3-authoring/content.json').read_text())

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
    for column, width in zip(t.columns, widths):
        column.width = Inches(width)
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
para('Table 1 Competency questions: expected answers (from document text) and observed answers (from the graph)', 'Heading 2')
table(['Question', 'Text', 'Expected', 'Observed'], c['cq_rows'], [.95, 2.3, 2.1, 1.52], 8.5)
para('Figure 1 Schema: classes, relationships and stable identifiers (kg/schema.ttl)', 'Heading 2')
doc.add_picture(str(r / 'reports/figures/kg-schema.png'), width=Inches(5.3))
para('Decision record: ' + c['adr'] + '. The brief calls it ADR 0001; that number was already used in Entry 2.')
doc.add_page_break(); heading('Comparison on the frozen holdout')
para('Table 2 Grounded exact match, 95% bootstrap intervals', 'Heading 2')
table(['Approach', 'MLflow run ID', 'id lookup', 'paraphrase', 'stock lookup', 'date in words', 'Fixed / broken'], c['comparison_rows'], [1.35, 1.45, .8, .85, .85, .85, .72], 8)
para(c['settings'])
para('Table 3 What the comparison does not show (run ' + c['limits_run'] + ')', 'Heading 2')
table(['Check', 'Result', 'Meaning'], c['limits_rows'], [2.2, 2.5, 2.17], 8.5)
heading('Checks and releases')
para('Table 4 One faulty change and its correction in CI', 'Heading 2')
table(['Step', 'Commit', 'Result', 'Link'], c['ci_rows'], [1.1, .75, 2.4, 2.62], 8.5)
para('Table 5 Release tags and rollback fingerprint (graph SHA-256)', 'Heading 2')
table(['Tag', 'Commit', 'Fingerprint', 'Content'], c['release_rows'], [1.2, .75, 2.8, 2.12], 8.5)
heading('Evidence and limits')
table(['Ref', 'Evidence', 'Path', 'Commit'], c['sources'], [.4, 1.75, 3.8, .92], 8.5)
para('The holdout answers and the graph come from the same documents, so 1.000 shows that the links are right for these templates, not that the knowledge is true. The reworded and wrong-fact checks were added after the main result was known. Availability dates are inferred from printed dates. The data is synthetic.')
for border in list(doc.styles.element.iter(qn('w:pBdr'))) + list(doc.element.iter(qn('w:pBdr'))):
    border.getparent().remove(border)
path = o / 'ARI3217-Entry-3.docx'; doc.save(path)
print('Saved', path, 'words including disclosure', word_count)
assert 400 <= word_count <= 600
