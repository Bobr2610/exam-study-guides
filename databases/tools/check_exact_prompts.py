"""Verify every title against the supplied official syllabus, preserving words, case, punctuation and order.
Requires pdftotext and PyMuPDF. Usage: python tools/check_exact_prompts.py ORIGINAL.pdf GUIDE.pdf
Only PDF whitespace and a discretionary hyphen at a line break may be ignored.
"""
import re,sys,subprocess
from pathlib import Path
import fitz
def spaces(s):return re.sub(r'\s+',' ',s).strip()
def layout_match(lines,expected):
    variants={''}
    for l in lines:
        l=spaces(l)
        if not l:continue
        nxt=set()
        for v in variants:
            if not v:nxt.add(l)
            else:
                nxt.add(v+' '+l)
                if v.endswith(('-', '\u00ad')):nxt.update((v[:-1]+l,v+l))
        # Prefix checking keeps only candidates compatible with punctuation-sensitive source.
        variants={x for x in nxt if (expected.startswith(x) or x.endswith(('-', '\u00ad')) and expected.startswith(x[:-1]))}
    return expected in variants
base,guide=map(Path,sys.argv[1:]); raw=subprocess.check_output(['pdftotext','-layout',str(base),'-']).decode()
starts=list(re.finditer(r'^\s{2,}(\d+)\.\u200b\s*',raw,re.M));assert len(starts)==30,len(starts)
official={}
for i,m in enumerate(starts):
    n=int(m[1]);assert n==i+1
    s=raw[m.end():starts[i+1].start() if i+1<len(starts) else len(raw)]
    lines=[x for x in s.splitlines() if x.strip() and not re.match(r'^\d+\.\s+',x)] # category headings begin at column 0 (indented continuation text does not)
    official[n]=spaces(' '.join(lines))
doc=fitz.open(guide);found={};toc={}
for pi,p in enumerate(doc,1):
    ls=[]
    for block in p.get_text('dict')['blocks']:
        for line in block.get('lines',[]):
            if line['spans'] and max(s['size'] for s in line['spans'])>17:
                ls.append(''.join(s['text'] for s in line['spans']))
    if ls and (m:=re.match(r'^(\d+)\.\s+(.*)',ls[0])):
        n=int(m[1]);assert n not in found
        assert layout_match([m[2],*ls[1:]],official[n]),(n,ls,official[n])
        found[n]=pi
    if 'Содержание' in p.get_text().splitlines()[:3]:
        # Poppler layout keeps the printed TOC number and page number even if PyMuPDF splits their blocks.
        rawtoc=subprocess.check_output(['pdftotext','-layout','-f',str(pi),'-l',str(pi),str(guide),'-']).decode()
        entries=list(re.finditer(r'^\s*(\d{1,2})\s{1,4}(?=[A-Za-zА-ЯЁ])',rawtoc,re.M))
        for i,m in enumerate(entries):
            n=int(m[1]);assert n in official,n
            section=rawtoc[m.end():entries[i+1].start() if i+1<len(entries) else len(rawtoc)]
            section=section.split('Два тренировочных варианта')[0].strip()
            end=re.search(r'\s+(\d{1,3})\s*$',section)
            assert end,(n,section)
            assert layout_match(section[:end.start()].splitlines(),official[n]),(n,section,official[n])
            toc[n]=int(end[1])
assert list(found)==list(range(1,31)),found
assert toc==found,(toc,found)
print('30/30 official titles matched exactly, including punctuation and all clauses; 30/30 full TOC entries match and point to their real starts.')
print('Page map:',found)
