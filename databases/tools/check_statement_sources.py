"""Check adjacent source-statement IDs and source-index line positions (no network)."""
import json,re
from pathlib import Path
R=Path(__file__).resolve().parents[1]
d=json.loads((R/'tools/statement_sources.json').read_text(encoding='utf-8')); seen=set(); locs={}
for x in d['statements']:
 ident=x['id'];assert ident not in seen,ident;seen.add(ident)
 p=R/x['file'];line=x['line'];ls=p.read_text(encoding='utf-8').splitlines()
 assert ls[line-2].startswith('% '+ident+' |'),(ident,p,line)
 assert ls[line-1].strip() and not ls[line-1].lstrip().startswith('%'),(ident,p,line)
 if x['kind'].startswith('авторский SQL/план'):
  assert ls[line-1].strip()==r'\begin{DBcode}',(ident,p,line)
 else:
  assert ls[line-1].strip()==x['statement'].strip(),(ident,p,line)
 locs.setdefault(str(p),set()).add(ident)
from collections import Counter
actual=Counter(x['file'].removeprefix('topics/') for x in d['statements'])
assert actual == Counter(d['counts']), (actual, d['counts'])
for i in range(1,31):assert any(x.startswith(f'Q{i:02}-S') for x in seen)
for p in R.rglob('*.tex'):
 tags=set(re.findall(r'^% ((?:Q\d\d-S\d+|Mtask-S\d+|Manswer-S\d+|Intro-S\d+|F-DB\S+)) \|',p.read_text(),re.M));assert tags==locs.get(str(p),set()),p
print('PASS: all',len(seen),'adjacent source statement markers match their actual source locations and index')
