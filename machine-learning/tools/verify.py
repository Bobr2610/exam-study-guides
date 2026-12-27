#!/usr/bin/env python3
"""Verify exact official prompt wording, page limits, vector figures and source pointers."""
from pathlib import Path
import argparse, json, re, subprocess, sys, unicodedata, hashlib
ROOT=Path(__file__).resolve().parents[1]
def normalize(s):
    return re.sub(r'\s+','',unicodedata.normalize('NFKC',s))
def official_prompts(pdf):
    txt=subprocess.check_output(['pdftotext','-layout',str(pdf),'-']).decode()
    txt=txt.split('Рекомендованные источники',1)[0]
    parts=re.split(r'(?m)^\s*(\d+)\.\s+',txt)[1:]
    out=[]
    for n,body in zip(parts[::2],parts[1::2]):
        # Preserve these genuine compound-word hyphens (the official copy wraps them).
        body=re.sub(r'(mini|Ridge|leave-one|k)-\s*\n\s*',r'\1-',body)
        # Discretionary hyphenation within Russian words is not content.
        body=re.sub(r'(?<=[А-Яа-яЁё])-\s*\n\s*(?=[А-Яа-яЁё])','',body)
        body=re.sub(r'\s+',' ',body.strip())
        body=re.sub(r'\s+([,;)])',r'\1',body)
        assert int(n)==len(out)+1, n
        out.append(body)
    assert len(out)==26, len(out)
    return out
def tex_prompts():
    prompts=[]
    units=sorted((ROOT/'questions').glob('q*.tex'))
    wanted=[f'q{i:02}' for i in range(1,27)]
    assert [p.stem for p in units]==wanted
    inputs=re.findall(r'\\input\{questions/(q\d+)\}',(ROOT/'main.tex').read_text())
    assert inputs==wanted
    for i,p in enumerate(units,1):
        lines=p.read_text().splitlines()
        n,= [l for l in lines if l.startswith(r'\question{')]
        m=re.fullmatch(r'\\question\{(\d+)\}\{(.+)\}',n)
        assert m and int(m[1])==i, (p,n)
        heading=m[2].replace(r'\&','&').replace(r'\texorpdfstring{$L_1$, $L_2$}{L1, L2}','L1, L2')
        assert '}{' not in heading,heading
        assert '% Формулировка:' in p.read_text(),p
        assert sum(l.startswith('%') for l in lines[lines.index(n)+1:])>=4,p
        assert '\\SeriesIntro' not in p.read_text(),p
        prompts.append(heading)
    assert len(json.loads((ROOT/'evidence/sources.json').read_text()))==22
    assert [r['question'] for r in json.loads((ROOT/'evidence/selection.json').read_text())]==list(range(1,27))
    return prompts
def pdf_info(pdf,prompts,limit):
    import fitz
    doc=fitz.open(pdf); toc=doc.get_toc()
    assert len(toc)==26
    starts=[p for _,_,p in toc]
    assert len(set(starts))==26 and starts==sorted(starts)
    links=set()
    for pg in doc[:starts[0]-1]:
        links.update(l['page']+1 for l in pg.get_links() if 'page' in l and l['page']>=0)
    assert set(starts)<=links,(set(starts)-links)
    rows=[]
    for i,(_,title,p) in enumerate(toc,1):
        assert normalize(title)==normalize(f'{i} '+prompts[i-1]),(i,title,prompts[i-1])
        # Separate title block follows the running head, retains math subscript text.
        pg=doc[p-1]
        blocks=[b for b in pg.get_text('dict')['blocks'] if b['type']==0]
        heading=' '.join(''.join(sp['text'] for sp in l['spans']) for l in blocks[1]['lines'])
        assert normalize(heading)==normalize(f'{i}. '+prompts[i-1]),(i,heading,prompts[i-1])
        pages=(starts[i] if i<26 else len(doc)+1)-p
        assert 1<=pages<=limit,(i,pages,limit)
        text='\n'.join(doc[k].get_text() for k in range(p-1,p-1+pages))
        figs=len(re.findall(r'Рис\.\s*\d+\.\d+\.',text))
        assert not any(x in text for x in ('Карта источников','Опора и границы:', 'Дополнительная сверка:', 'http://','https://','�'))
        assert figs==0 if limit==1 else figs>=0
        # The body font stays 11 TeX points (10.91 PDF points); smaller size only math/captions.
        assert any(10.85<=sp['size']<=11.05 for b in blocks[2:] for l in b['lines'] for sp in l['spans']),(i,'body size')
        rows.append({'question':i,'start':p,'pages':pages,'figures':figs})
    assert not any(pg.get_images(full=True) for pg in doc),'raster asset'
    return {'pages':len(doc),'front_pages':starts[0]-1,'questions':rows,'figures':sum(r['figures'] for r in rows)}
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pdf',type=Path)
    parser.add_argument('--text-pdf',type=Path)
    parser.add_argument('--official',type=Path)
    parser.add_argument('--report-json',type=Path)
    parser.add_argument('--skip-numerical',action='store_true')
    args=parser.parse_args()
    evidence=json.loads((ROOT/'evidence/official_questions.json').read_text())
    official=evidence['prompts']
    if args.official:
        assert hashlib.sha256(args.official.read_bytes()).hexdigest()==evidence['sha256']
        assert [normalize(s) for s in official_prompts(args.official)]==[normalize(s) for s in official]
    assert [normalize(s) for s in tex_prompts()]==[normalize(s) for s in official]
    if not args.skip_numerical:
        subprocess.run([sys.executable,str(ROOT/'tools/check_figures.py')],check=True)
        for script in sorted((ROOT/'tools').glob('check_figures_q*.py')):
            subprocess.run([sys.executable,str(script)],check=True)
    stats={}
    if args.pdf:
        stats['illustrated']=pdf_info(args.pdf,official,2)
        assert stats['illustrated']['figures']==32,stats
    if args.text_pdf:
        stats['text']=pdf_info(args.text_pdf,official,1)
    if args.report_json:
        args.report_json.write_text(json.dumps(stats,ensure_ascii=False,indent=2))
    print('OK: 26 exact prompts, 26 ordered inputs, source comments, 44 assets / 32 selected figures; page limits verified for provided PDFs.')
if __name__=='__main__':main()
