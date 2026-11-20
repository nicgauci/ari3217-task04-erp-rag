from pathlib import Path
import json
r=Path('ARI3217-Task04')
content=json.loads((r/'docs/entry-1-authoring/content.json').read_text())
text='\n\n'.join(content['reflection'])
words=len((text+' '+content['ai_disclosure']).split())
assert 400<=words<=600
print('Reflection including disclosure:',words)
out=r/'tmp/entry-1'
out.mkdir(parents=True,exist_ok=True)
(out/'reflection.txt').write_text(text+'\n\nAI assistance disclosure\n'+content['ai_disclosure']+'\n')
