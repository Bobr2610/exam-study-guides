#!/usr/bin/env python3
"""Recreate disposable evidence extracts from the user's own PDF copies. No network."""
import argparse, hashlib, json
from pathlib import Path
import fitz
def copy_passage(pdf, page):
    """Select a page listed in evidence_ranges.json; keep a bounded text excerpt."""
    with fitz.open(pdf) as doc:
        if not (1 <= page <= len(doc)):
            raise ValueError(f"{pdf.name}: page {page} absent")
        text=doc[page-1].get_text(sort=True)
    # The lecture PDF contains Cyrillic printed with a legacy character map.
    if sum(c in "àáâãäåæçèéêëìíîïðñòóôõö÷øùúûüýþÿ" for c in text)>15:
        text="".join(c.encode("latin1").decode("cp1251",errors="replace") if 160<=ord(c)<=255 else c for c in text)
    return text.strip()[:3600]
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources",required=True,type=Path,help="Directory with the user's original files")
    parser.add_argument("--out",required=True,type=Path,help="Fresh private working directory")
    args=parser.parse_args()
    base=Path(__file__).parent
    records={r["n"]:r for r in json.loads((base/"source_files.json").read_text())}
    groups=json.loads((base/"evidence_ranges.json").read_text())
    args.out.mkdir(parents=True,exist_ok=False)
    seen=set()
    for topic, entries in groups.items():
        lines=[f"Тема {topic}. Временная выписка; в публикацию не включать."]
        for n,pages in entries:
            if not pages: continue
            row=records[n]; p=args.sources/row["name"]
            if n not in seen:
                digest=hashlib.sha256(p.read_bytes()).hexdigest()
                if digest!=row["sha256"]: raise ValueError(f"Different source edition: {row['name']}")
                seen.add(n)
            for page in pages:
                lines += [f"\n[{row['name']}; PDF {page}]",copy_passage(p,page)]
        if topic=="11":
            lines+=["Самостоятельная математика цепных дробей: DLMF §1.12(i–ii), уравнения 1.12.1, 1.12.5. Внешний текст не копируется."]
        (args.out/f"topic_{topic}.txt").write_text("\n".join(lines),encoding="utf-8")
if __name__=="__main__": main()
