#!/usr/bin/env python3
"""Offline A4 pagination from exact AFN1 glyph data and native Writer grid.

No printer/network/guest write. Output is a deterministic bitmap-derived
vector PDF, deliberately not selectable text or substituted host glyphs.
"""
import argparse,struct
from pathlib import Path
from atlas_atx3_gui_font import decode_font

COLS=56
CELL_PITCH=14
GRID_WIDTH=COLS*CELL_PITCH
GRID_HEIGHT=1165 # floor((841.89 - 2*56.69) / .625)
PAGE_W,PAGE_H=595.28,841.89
LEFT,TOP,SCALE=52.64,56.69,0.625

def layout(text,raw_font):
    if not isinstance(text,str) or len(text)>1024 or any(ch!="\n" and not 32<=ord(ch)<=126 for ch in text):
        raise ValueError("Writer requires <=1024 printable ASCII/LF characters")
    glyphs=decode_font(raw_font)
    _,_,_,_,_,_,ascent,height=struct.unpack_from("<8H",raw_font)
    pitch=max(17,height);page_rows=GRID_HEIGHT//pitch
    pages=[[]];row=col=0
    def assure(r):
        page=r//page_rows
        while page>=len(pages):pages.append([])
        return page
    for ch in text:
        # Exact native viewport rule: wrap before each character,
        # including a newline immediately after a full row.
        if col==COLS:row+=1;col=0
        page=assure(row)
        if ch=="\n":
            row+=1;col=0;assure(row)
            continue
        g=glyphs[ord(ch)];x=col*CELL_PITCH+g.left;y=(row%page_rows)*pitch+ascent+g.top
        col+=1
        # Same whole-glyph clipping rule as ROM; physical page grid
        # clips at its own row-count boundary, not the scroll viewport.
        if x<0 or y<0 or x+g.width>GRID_WIDTH or y+g.height>page_rows*pitch:continue
        for dy,mask in enumerate(g.rows[:g.height]):
            dx=0
            while dx<g.width:
                if not (mask>>dx&1):dx+=1;continue
                start=dx
                while dx<g.width and mask>>dx&1:dx+=1
                pages[page].append([x+start,y+dy,dx-start])
    return {"columns":COLS,"rowPitch":pitch,"pageRows":page_rows,"pages":pages}

def pdf(text,raw_font):
    plan=layout(text,raw_font)
    objects=["","<< /Type /Catalog /Pages 2 0 R >>",""]
    kids=[]
    for runs in plan["pages"]:
        page=len(objects);stream=page+1;kids.append(f"{page} 0 R")
        objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595.28 841.89] /Resources << >> /Contents {stream} 0 R >>")
        contents="0 g\n"+"".join(f"{LEFT+x*SCALE:.3f} {PAGE_H-TOP-(y+1)*SCALE:.3f} {w*SCALE:.3f} 0.625 re\n" for x,y,w in runs)
        if runs:contents+="f\n"
        objects.append(f"<< /Length {len(contents)} >>\nstream\n{contents}endstream")
    objects[2]=f"<< /Type /Pages /Count {len(kids)} /Kids [{' '.join(kids)}] >>"
    out="%PDF-1.4\n";offsets=[0]
    for i,body in enumerate(objects[1:],1):
        offsets.append(len(out));out+=f"{i} 0 obj\n{body}\nendobj\n"
    xref=len(out)
    out+=f"xref\n0 {len(objects)}\n0000000000 65535 f \n"
    out+="".join(f"{x:010d} 00000 n \n" for x in offsets[1:])
    out+=f"trailer\n<< /Size {len(objects)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    return out.encode("ascii")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("font",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    with a.source.open("rb") as f:raw=f.read(1025)
    # Native OPEN normalizes CRLF; CLI applies the same normalization.
    if len(raw)>1024:raise ValueError("source exceeds input capacity")
    text=raw.decode("ascii").replace("\r\n","\n")
    with a.font.open("rb") as f:font=f.read(4007)
    result=pdf(text,font)
    with a.output.open("xb") as f:f.write(result)
    print(f"Writer A4 PDF ({len(layout(text,font)['pages'])} pages), no printer contacted")
