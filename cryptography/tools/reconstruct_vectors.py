from pathlib import Path
import argparse, hashlib, json, re, subprocess, tempfile, xml.etree.ElementTree as ET
from html import escape
import fitz
import numpy as np

def sha(buf):
    return hashlib.sha256(buf).hexdigest()

def from_svg(svg):
    # MuPDF's SVG reader currently drops stroke dash arrays when converting
    # to PDF. Inkscape preserves those patterns; use it for the figures that
    # contain them. The others use the lightweight native SVG/PDF device.
    if 'stroke-dasharray=' in svg:
        with tempfile.TemporaryDirectory(prefix="vector-export-") as directory:
            a=Path(directory)/"art.svg"; b=Path(directory)/"art.pdf"
            a.write_text(svg)
            subprocess.run(["inkscape","--export-type=pdf","--export-filename="+str(b),str(a)],
                           check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            return b.read_bytes()
    with fitz.open("svg",svg.encode("utf-8")) as doc:
        return doc.convert_to_pdf()

def raster_rgb(pdf, scale):
    with fitz.open("pdf",pdf) as doc:
        page=doc[0]
        pix=page.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False)
        return np.frombuffer(pix.samples,dtype=np.uint8).reshape((pix.height,pix.width,3)).copy()

def rgb_error(a,b):
    if a.shape!=b.shape:
        raise ValueError(f"Geometry mismatch {a.shape} vs {b.shape}")
    delta=np.abs(a.astype(np.int16)-b.astype(np.int16))
    return dict(mean_absolute_rgb_error=round(float(delta.mean()),6),
                exact_rgb_channel_fraction=round(float((delta==0).mean()),6),
                fraction_pixels_any_channel_gt30=round(float((delta.max(axis=2)>30).mean()),6),
                maximum_channel_error=int(delta.max()))

def calibrate_colors(svg, source_pixels, vector_pixels):
    """Match the visible sRGB palette, rather than copying the PDF's device-color numbers.
    Native coordinates, curves, glyph contours and order stay unchanged. Reference pixels
    are only measured in RAM; they are never embedded in the resulting SVG or PDF."""
    x=source_pixels.reshape(-1,3)
    y=vector_pixels.reshape(-1,3)
    palette={}
    pattern=r'((?:fill|stroke)="#)([A-Fa-f0-9]{6})(")'
    for h in sorted(set(re.findall(r'(?:fill|stroke)="#([A-Fa-f0-9]{6})"',svg))):
        c=np.array([int(h[i:i+2],16) for i in [0,2,4]])
        mask=np.all(y==c,axis=1)
        if int(mask.sum())<20:continue
        samples=x[mask]
        med=np.median(samples,axis=0).round().astype(int)
        # Exact flat-color samples must have mutually consistent target appearance.
        if (np.abs(samples.astype(np.int16)-med).max(axis=1)<3).mean()<.8:continue
        dst=''.join(f'{v:02x}' for v in med)
        if dst!=h:palette[h]=dst
    new_svg=re.sub(pattern,lambda m:m.group(1)+palette.get(m.group(2),m.group(2))+m.group(3),svg)
    return new_svg,palette

def isolate_and_draw(source, rec):
    original=source[rec["pdf_page"]-1]
    region=fitz.Rect(*rec["rect"])
    # The source area itself must not contain any raster graphics.
    assert not [im for im in original.get_image_info(xrefs=True)
                if fitz.Rect(im["bbox"]).intersects(region)], rec["id"]
    source_vectors=sum(1 for g in original.get_drawings() if g["rect"].intersects(region))
    original_pix=original.get_pixmap(matrix=fitz.Matrix(5,5),clip=region,alpha=False)
    orig=np.frombuffer(original_pix.samples,dtype=np.uint8).reshape((original_pix.height,original_pix.width,3)).copy()
    # A disposable working page is used only to isolate the area before reconstructing
    # its drawing commands. Content outside all four sides is removed, not hidden in
    # the output. Applied redactions are not exported as graphical marks.
    with fitz.open() as tmp:
        tmp.insert_pdf(source,from_page=rec["pdf_page"]-1,to_page=rec["pdf_page"]-1)
        page=tmp[0]
        W,H=page.rect.width,page.rect.height
        assert page.cropbox==page.rect
        for margin in (fitz.Rect(0,0,W,region.y0),fitz.Rect(0,region.y1,W,H),
                       fitz.Rect(0,region.y0,region.x0,region.y1),fitz.Rect(region.x1,region.y0,W,region.y1)):
            if not margin.is_empty:
                page.add_redact_annot(margin,fill=False,cross_out=False)
        page.apply_redactions(images=1,graphics=1,text=0)
        page.set_cropbox(region)
        # MuPDF SVG drawing device issues new paths, path uses, clipping paths and
        # precise vector glyph outlines with original positioning. No screenshot is used.
        svg=page.get_svg_image(text_as_path=True)
        svg=re.sub(r'(<svg[^>]*?\bwidth=")([0-9.]+)(")',r'\g<1>\g<2>pt\3',svg,count=1)
        svg=re.sub(r'(<svg[^>]*?\bheight=")([0-9.]+)(")',r'\g<1>\g<2>pt\3',svg,count=1)
        visible_text=page.get_text().strip()
    plain_pdf=from_svg(svg)
    plain_rgb=raster_rgb(plain_pdf,5)
    before=rgb_error(orig,plain_rgb)
    if 'stroke-dasharray=' in svg:
        # Derive flat RGB colors from the exact SVG device colors. Inkscape
        # adds its own PDF color conversion, so its observed color can differ
        # slightly from the original hex value; mask only on the unstyled
        # MuPDF color reference. Dash geometry is restored by Inkscape below.
        with fitz.open("svg",svg.encode("utf-8")) as raw:
            calibration_rgb=raster_rgb(raw.convert_to_pdf(),5)
    else:
        calibration_rgb=plain_rgb
    adjusted,palette=calibrate_colors(svg,orig,calibration_rgb)
    adj_pdf=from_svg(adjusted); adj_rgb=raster_rgb(adj_pdf,5)
    candidate=rgb_error(orig,adj_rgb)
    if candidate["mean_absolute_rgb_error"]<=before["mean_absolute_rgb_error"]:
        svg=adjusted; final_rgb=adj_rgb
    else:
        palette={}; final_rgb=plain_rgb
    metadata=f'<title>{escape(rec["label"])} — {escape(rec["meaning"])}</title><desc>Vector reconstruction; physical source page {rec["pdf_page"]}, source coordinates {rec["rect"]}. Original labels are editable vector glyph paths, not raster pixels.</desc>'
    k=svg.index(">",svg.index("<svg"))+1
    svg=svg[:k]+"\n"+metadata+"\n"+svg[k:]
    root=ET.fromstring(svg)
    tags=[e.tag.split('}')[-1] for e in root.iter()]
    assert "image" not in tags and "foreignObject" not in tags and "data:image" not in svg
    final_pdf=from_svg(svg); final_rgb=raster_rgb(final_pdf,5); stats=rgb_error(orig,final_rgb)
    with fitz.open("pdf",final_pdf) as pdf:
        assert len(pdf)==1
        assert not pdf[0].get_images() and not pdf[0].get_image_info(xrefs=True)
        assert abs(pdf[0].rect.width-region.width)<.01 and abs(pdf[0].rect.height-region.height)<.01
        drawings=pdf[0].get_drawings()
        pdf_paths=len(drawings)
        dash_count=sum(1 for path in drawings if path.get("dashes") and path["dashes"]!="[] 0")
        assert pdf_paths>0
        if 'stroke-dasharray=' in svg: assert dash_count>0
    return svg,final_pdf,stats,dict(source_vector_paths=source_vectors,svg_paths=tags.count("path"),svg_path_uses=tags.count("use"),
           output_pdf_vector_paths=pdf_paths,output_pdf_dashed_paths=dash_count,
           export_backend="Inkscape (dash arrays)" if "stroke-dasharray=" in svg else "MuPDF vector SVG/PDF",
           output_raster_images=0,source_raster_images_in_region=0,
           color_calibration=palette,source_text_extracted=visible_text,reference_mean_error_before_calibration=before["mean_absolute_rgb_error"],
           source_region_width_pt=region.width,source_region_height_pt=region.height),orig,final_rgb

def main():
    parser=argparse.ArgumentParser(description="Reconstruct all selected educational illustrations as editable vector paths; no image assets.")
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--comparison",type=Path,help="Optional private side-by-side temporary renders; never part of the deliverable.")
    args=parser.parse_args()
    manifest=json.loads((Path(__file__).parent/"figure_crops.json").read_text())
    if sha(args.source.read_bytes())!=manifest["source_sha256"]:
        raise ValueError("Textbook differs from the checked edition")
    args.out.mkdir(parents=True,exist_ok=True)
    if args.comparison:args.comparison.mkdir(parents=True,exist_ok=True)
    records=[]
    with fitz.open(args.source) as source:
        for rec in manifest["figures"]:
            svg,pdf,stats,detail,orig,new=isolate_and_draw(source,rec)
            a=args.out/(rec["id"]+".svg"); b=args.out/(rec["id"]+".pdf")
            a.write_text(svg);b.write_bytes(pdf)
            record=dict(id=rec["id"],topic=rec["topic"],label=rec["label"],pdf_page=rec["pdf_page"],rect=rec["rect"],meaning=rec["meaning"],
                        svg_sha256=sha(a.read_bytes()),pdf_sha256=sha(b.read_bytes()),**detail,**stats)
            records.append(record)
            print(rec["id"],"paths",detail["output_pdf_vector_paths"],"raster",0,
                  "MAE",stats["mean_absolute_rgb_error"],"delta>30",stats["fraction_pixels_any_channel_gt30"],flush=True)
            if args.comparison:
                from PIL import Image,ImageDraw
                old=Image.fromarray(orig); now=Image.fromarray(new)
                W,H=old.size
                maxw=680;thumb=(min(W,maxw),max(1,round(H*min(W,maxw)/W)))
                old=old.resize(thumb,Image.Resampling.LANCZOS);now=now.resize(thumb,Image.Resampling.LANCZOS)
                panel=Image.new("RGB",(2*thumb[0]+30,thumb[1]+35),"white")
                panel.paste(old,(5,25));panel.paste(now,(thumb[0]+25,25))
                dr=ImageDraw.Draw(panel);dr.text((5,5),"SOURCE",fill="black")
                dr.text((thumb[0]+25,5),"VECTOR",fill="black")
                panel.save(args.comparison/(rec["id"]+".jpg"),quality=96)
    (args.out/"vector_reconstruction.json").write_text(json.dumps(dict(source_filename=manifest["source_filename"],
        source_sha256=manifest["source_sha256"],comparison_scale=5,reconstruction_method="MuPDF PDF-to-SVG vector path/glyph reconstruction of isolated regions, flat-palette calibration, SVG-to-PDF (Inkscape when dashed); no embedded raster",
        figures=records),ensure_ascii=False,indent=2)+"\n")

if __name__=="__main__":
    main()

