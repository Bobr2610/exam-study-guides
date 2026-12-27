"""Verify the official topic coverage and the frozen standalone study style. Pass a PDF as the only argument to verify its extracted text (requires pdftotext)."""
import json, hashlib, re, subprocess, sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
normalize=lambda t: re.sub(r'[^а-яёa-z0-9]','',t.lower())
manifest=json.loads((root/'tools/coverage.json').read_text(encoding='utf-8'))
assert list(manifest)==[str(i) for i in range(1,31)]
assert hashlib.sha256((root/'studyseries.sty').read_bytes()).hexdigest()=='7133406ed6abbac2989ad52c9bdf7ee58073c2d0fa4bec8c8ea4a60cc82c4a20'
pages=subprocess.check_output(['pdftotext','-raw',sys.argv[1],'-']).decode('utf-8').split('\f') if len(sys.argv)>1 else None
text=normalize('\n'.join(pages)) if pages is not None else None
if pages is not None:
    assert 'учебная серия' not in ' '.join(pages).lower()
    assert not re.search(r'(?im)^\s*(?:Глава\s+\d|Том\s+(?:I{1,3}|IV|\d))','\n'.join(pages))
starts=[]
for n,item in manifest.items():
    src=(root/'topics'/('%02d.tex'%int(n))).read_text(encoding='utf-8'); assert item['scope'] in src, n
    if text is not None:
        assert normalize(item['scope']) in text, n
        prefix=normalize(n+'. '+item['scope'])
        candidates=[page+1 for page,raw in enumerate(pages) if 'содержание' not in raw[:80].lower() and 0<=normalize(raw).find(prefix)<80]
        assert len(candidates)==1,(n,candidates)
        starts.append(candidates[0])
if pages is not None:
    assert starts==sorted(set(starts)) and len(starts)==30,starts
    print('Official topic opening pages:',starts)
print('PASS: 30 numbered exam topics and standalone style verified.')
