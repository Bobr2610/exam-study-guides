"""Make private, disposable source excerpts from the original authorized lecture PDFs.
Usage: python tools/extract_sources.py SOURCE_DIRECTORY --out private_sources
No originals or long copied excerpts are included in the distributable project.
Stage 1 also accepts --text-dir containing the Library's full text extracts lec1.txt ... lec7.txt.
"""
from pathlib import Path
import argparse, re, json, subprocess, hashlib
P=argparse.ArgumentParser(description=__doc__)
P.add_argument('source_directory',nargs='?',type=Path)
P.add_argument('--text-dir',type=Path)
P.add_argument('--out',type=Path,required=True)
P.add_argument('--official',type=Path,help='Optional authorized two-page exam topics PDF or its Library text export')
args=P.parse_args()
args.out.mkdir(parents=True,exist_ok=True)
source_map=json.loads((Path(__file__).parent/'sources.json').read_text(encoding='utf-8'))
def copy_source(lecture):
    i=lecture['lecture']
    if args.text_dir:
        text=(args.text_dir/('lec%d.txt'%i)).read_text(encoding='utf-8')
        text=re.sub(r'<PARSED TEXT FOR PAGE: (\d+) / \d+>',lambda m:'\n[PDF '+m.group(1)+']\n',text)
    else:
        if not args.source_directory: P.error('Supply source_directory or --text-dir')
        file=args.source_directory/lecture['filename']
        raw=subprocess.check_output(['pdftotext','-layout',str(file),'-']).decode('utf-8')
        pages=raw.split('\f')
        text='\n'.join('[PDF %d]\n%s'%(j+1,s) for j,s in enumerate(pages) if s.strip())
    dest=args.out/('L%02d.txt'%i); dest.write_text(text,encoding='utf-8')
    return {'lecture':i,'snapshot_text_sha256':hashlib.sha256(text.encode()).hexdigest(),'characters':len(text)}
report=[copy_source(row) for row in source_map]
if args.official:
    official=(subprocess.check_output(['pdftotext','-layout',str(args.official),'-']).decode('utf-8') if args.official.suffix.lower()=='.pdf' else args.official.read_text(encoding='utf-8'))
    (args.out/'exam-topics-private.txt').write_text(official,encoding='utf-8')
    report.append({'document':'official exam topics','pages':2,'characters':len(official),'snapshot_text_sha256':hashlib.sha256(official.encode()).hexdigest()})
(args.out/'manifest.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
