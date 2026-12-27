#!/usr/bin/env python3
"""Build disposable per-question evidence notes from locally supplied originals only.
No downloads, OCR, notebook execution, or writing into the original folder.
"""
from pathlib import Path
from html.parser import HTMLParser
from functools import lru_cache
import argparse, json, re, subprocess

ROOT = Path(__file__).resolve().parents[1]
def select_numbers(spec):
    result=[]
    for part in spec.split(','):
        ends=[int(i) for i in part.split('-')]
        if len(ends)>2 or min(ends)<1 or ends[-1]<ends[0]: raise ValueError(spec)
        result.extend(range(ends[0],ends[-1]+1))
    return list(dict.fromkeys(result))

class Visible(HTMLParser):
    def __init__(self):
        super().__init__(); self.hide=0; self.parts=[]
    def handle_starttag(self,tag,attrs):
        if tag in ('style','script'): self.hide+=1
        if tag in ('h1','h2','h3','p','li','section','tr'): self.parts.append('\n')
    def handle_endtag(self,tag):
        if tag in ('style','script'): self.hide=max(0,self.hide-1)
    def handle_data(self,data):
        if not self.hide: self.parts.append(data)

@lru_cache(maxsize=32)
def units(path):
    if path.suffix=='.pdf':
        raw=subprocess.check_output(['pdftotext','-layout',str(path),'-']).decode('utf-8')
        return 'страница PDF', raw.split('\f')[:-1]
    if path.suffix=='.ipynb':
        cells=json.loads(path.read_text(encoding='utf-8'))['cells']
        return 'ячейка (с 1)', [''.join(c.get('source',[])) for c in cells]
    text=path.read_text(encoding='utf-8-sig')
    if path.suffix=='.html':
        visible=Visible(); visible.feed(text)
        return 'заметка', [''.join(visible.parts)]
    if path.suffix=='.txt':
        return 'вопрос теста', re.split(r'(?m)^Вопрос\s+\d+\s*$',text)[1:]
    raise ValueError(path.suffix)

def copy_source_passages(path, selection):
    """Select exact pages / cells / question numbers, keeping local provenance."""
    label,items=units(path)
    ns=range(1,len(items)+1) if selection=='all' else select_numbers(selection)
    return '\n\n'.join(f'### {path.name} · {label} {i}\n{items[i-1].strip()}' for i in ns)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--originals',type=Path,required=True)
    parser.add_argument('--scratch',type=Path,required=True)
    args=parser.parse_args()
    base=args.originals.resolve(); out=args.scratch.resolve()
    if base==out or base in out.parents or out==ROOT or ROOT in out.parents:
        parser.error('Use a separate scratch folder outside originals and source project.')
    out.mkdir(parents=True,exist_ok=True)
    sources={x['key']:x for x in json.loads((ROOT/'evidence/sources.json').read_text())}
    topics=json.loads((ROOT/'evidence/selection.json').read_text())
    for q in topics:
        chunks=[f"# {q['question']}. {q['title']}\nТолько рабочая выписка; в PDF не включается."]
        for s in q['selections']:
            f=base/sources[s['source']]['name']
            if f.resolve().parent!=base: raise ValueError('Unsafe source path')
            chunks.append(copy_source_passages(f,s['select']))
        (out/f"q{q['question']:02}.txt").write_text('\n\n'.join(chunks),encoding='utf-8')
    print(f'{len(topics)} evidence files in {out}')

if __name__=='__main__': main()
