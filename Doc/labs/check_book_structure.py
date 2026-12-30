#!/usr/bin/env python3
"""Offline structural check: relative links, GitHub-style heading anchors,
fences, table columns and Mermaid block types/delimiters. Not a Mermaid
renderer, not external-link checking or a proof of circuit correctness.
"""
from pathlib import Path
from urllib.parse import unquote
from collections import Counter
import re
import argparse
import unicodedata

DOC = Path(__file__).resolve().parents[1]
BOOK = DOC / "hack_plus_lehrbuch.md"

def outside_fences(path):
    outside=[]
    blocks=[]
    fence=None
    for i, line in enumerate(path.read_text().splitlines(),1):
        m=re.match(r"^\s*(`{3,}|~{3,})(.*)$",line)
        if fence is None and m:
            fence=(m.group(1),m.group(2).strip(),i)
            body=[]
        elif fence is not None:
            if m and m.group(1)[0]==fence[0][0] and len(m.group(1))>=len(fence[0]) and not m.group(2).strip():
                blocks.append((fence[1],fence[2],body))
                fence=None
            else:
                body.append(line)
        else:
            outside.append((i,line))
    assert fence is None, (path,"unclosed fence",fence)
    return outside,blocks

def headings(lines):
    result=set()
    counts=Counter()
    for _,line in lines:
        m=re.match(r"^#{1,6}\s+(.+)$",line)
        if not m: continue
        base="".join(c for c in m.group(1).lower()
                     if c in "_- " or unicodedata.category(c)[0] in "LN").replace(" ","-")
        name=base
        while name in result:
            counts[base]+=1
            name=f"{base}-{counts[base]}"
        result.add(name)
    return result

def check_diagram(start,body):
    assert body and body[0].strip().split()[0] in {"graph","flowchart","stateDiagram-v2","sequenceDiagram"}, start
    # In quoted node labels, bracket-like characters are text.
    for i,line in enumerate(body,start+1):
        assert line.count('"')%2==0,(i,"unbalanced quoted Mermaid label")
        masked=re.sub(r'"[^"]*"',"",line)
        # Diagrams here use individual node shapes per line.
        assert masked.count("[")==masked.count("]"),(i,"unbalanced node brackets")
        assert masked.count("{")==masked.count("}"),(i,"unbalanced decision braces")
    if body[0].strip().split()[0] in {"graph","flowchart"}:
        assert sum(x.strip().startswith("subgraph ") for x in body)==sum(x.strip()=="end" for x in body),start

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,default=BOOK)
    parser.add_argument("--volume",choices=("system","basic","c"),default="system")
    args=parser.parse_args();book=args.source.resolve()
    lines,blocks=outside_fences(book)
    anchors=headings(lines)
    links=Counter()
    tables=rows=0
    cols=None
    table_start=None
    for i,line in lines:
        for target in re.findall(r"\[[^\]\n]+\]\(([^)\s]+)\)",line):
            if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:",target):
                links["external"]+=1
                continue
            path,sep,frag=target.partition("#")
            file=(book.parent/unquote(path)).resolve() if path else book
            assert file.exists(),(i,"missing path",target)
            if sep:
                target_anchors=anchors if file==book else headings(outside_fences(file)[0])
                assert unquote(frag) in target_anchors,(i,"missing anchor",target)
            links["local"]+=1
        if line.startswith("|") and line.endswith("|"):
            n=len(re.findall(r"(?<!\\)\|",line))-1
            if cols is None:
                cols=n
                table_start=i
                tables+=1
            assert cols==n,(i,"table column mismatch",table_start,cols,n)
            rows+=1
        else:
            cols=None
    diagrams=[(i,b) for lang,i,b in blocks if lang=="mermaid"]
    for i,b in diagrams:check_diagram(i,b)
    # Main part must retain all 20 numbered chapter headings, in order.
    numbered=[int(m.group(1)) for _,l in lines if (m:=re.match(r"^# (\d+) ",l))]
    if args.volume=="system":
        assert numbered==list(range(1,21)),numbered
        section_summary="20 chapters"
    elif args.volume=="basic":
        lessons=[int(m.group(1)) for _,l in lines if (m:=re.match(r"^## Lektion (\d+) ",l))]
        assert lessons==list(range(1,17)),lessons
        refs=[int(m.group(1)) for _,l in lines if (m:=re.match(r"^## (\d+)\. ",l))]
        assert refs==list(range(1,38)),refs
        section_summary="16 beginner lessons, 37 reference chapters"
    else:
        lessons=[int(m.group(1)) for _,l in lines if (m:=re.match(r"^# Lektion (\d+) ",l))]
        assert lessons==list(range(1,11)),lessons
        section_summary="10 beginner lessons"
    print(f"PASS {len(anchors)} heading anchors, {links['local']} local links, {links['external']} external link occurrences (not fetched), "
          f"{len(blocks)} balanced fences, {tables} tables/{rows} rows, {len(diagrams)} basic Mermaid structures, {section_summary}")

if __name__=="__main__":
    main()
