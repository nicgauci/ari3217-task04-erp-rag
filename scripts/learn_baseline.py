"""Run the original notebook code unchanged and print a worked lookup example.

Uses the existing extracted-text cache when available. This is a learning run,
not a fresh-install or container reproducibility check.
"""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ['DATASETS_TASKS_DATA'] = str(ROOT / 'data')
os.environ.setdefault('MPLBACKEND', 'Agg')
os.environ.setdefault('MPLCONFIGDIR', '/tmp/ari3217-matplotlib')
notebook = json.loads((ROOT / 'notebooks/04_erp_document_rag.original.ipynb').read_text())
namespace = {'__name__': '__main__'}
namespace['display'] = lambda *items, **kwargs: None
for index, cell in enumerate(notebook['cells']):
    if cell['cell_type'] == 'code':
        exec(compile(''.join(cell['source']), f'original-notebook-cell-{index}', 'exec'), namespace)

print('\n--- YOUR FIRST WORKED EXAMPLE ---')
gold = namespace['gold']
example = gold[(gold['family'] == 'id lookup') & (gold['field'] == 'total')].iloc[0]
retriever = namespace['RETRIEVERS']['BM25 + id/month filter + type routing']
value, citation = namespace['answer'](example.question, example.field, retriever)
print('Question:', example.question)
print('Expected answer from the parsed source:', example.answer)
print('System answer:', value)
print('Supporting document:', citation)
print('Answer matches:', value == example.answer)
print('Citation is relevant:', citation in example.relevant)
print('\nDOCUMENT COUNTS')
print(namespace['docs'].doc_type.value_counts().to_string())
print('\nANSWER QUALITY (correct answer AND relevant citation)')
print(namespace['grounded'](retriever).to_string())
