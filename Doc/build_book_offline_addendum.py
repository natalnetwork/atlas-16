#!/usr/bin/env python3
"""Offline fallback for simple flowchart C volume and system addenda.

Uses the same editorial colors/type families as build_book_pdf. No browser
or external asset fetching. For system addenda, preserve all existing PDF
pages; a complete canonical Chromium rebuild remains the normal process.
Only the explicitly supported flowchart subset is rendered; fail closed.
"""
import argparse, base64, html, json, re, subprocess
from pathlib import Path
from urllib.parse import urlparse, unquote
import fitz
from weasyprint import HTML,default_url_fetcher
from build_book_pdf import CSS

NODE=re.compile(r'^([A-Za-z][A-Za-z0-9]*)(?:(\[|\{)"([^"\n]+)"(\]|\}))?$')
EDGE=re.compile(r'^(.*?)\s*-->\s*(?:\|([^|\n]+)\|\s*)?(.*?)$')
MERMAID=re.compile(r'<pre class="mermaid"><code>(.*?)</code></pre>',re.S)
EXTRA_CSS=r'''
@page {
 size:A4; margin:18mm 17mm 19mm;
 @top-right {content: var(--book-header);font:7pt "Noto Sans"; color:#4a6575;}
 @bottom-left {content:"Entwicklungsedition · vor Version 1.0";font:7pt "Noto Sans";color:#4a6575;}
 @bottom-right {content:counter(page);font:7pt "Noto Sans";color:#4a6575;}
}
body {font-size:9.27pt}
h1 {font-size:20.7pt}
h2 {font-size:14.4pt}
h3 {font-size:11.1pt}
h4 {font-size:9.9pt}
pre {font-size:7.3pt}
table {font-size:7.83pt}
figure {margin:3mm 0;break-inside:avoid}
figure img {display:block;max-width:100%;max-height:105mm;width:auto;height:auto;margin:auto}
figcaption {font-size:7.7pt}
.cover {min-height:0;break-after:page;padding-top:16mm}
.cover h1 {font-size:30.6pt}
.toc-page {float:right}
li > a[href^="#"]::after {content:leader(".") target-counter(attr(href),page);color:#345566;font-size:8pt}
'''
def q(s):return json.dumps(s,ensure_ascii=False)

def diagram(source):
    lines=source.strip().splitlines();header=lines.pop(0)
    directions={'flowchart LR':'LR','flowchart TD':'TB','flowchart TB':'TB'}
    if header not in directions:raise ValueError(f'Unsupported flowchart: {header}')
    nodes={};edges=[]
    def node(raw):
        m=NODE.fullmatch(raw.strip())
        if not m:raise ValueError(f'Unsupported node: {raw}')
        name,op,text,cl=m.groups()
        if op:
            if (op,cl) not in (('[',']'),('{','}')):raise ValueError(raw)
            value=(text,'diamond' if op=='{' else 'box')
            if name in nodes and nodes[name]!=value:raise ValueError(raw)
            nodes[name]=value
        return name
    for line in lines:
        if not line.strip():continue
        m=EDGE.fullmatch(line.strip())
        if not m:raise ValueError(f'Unsupported edge: {line}')
        a,label,b=m.groups();edges.append((node(a),node(b),label))
    assert nodes and all(a in nodes and b in nodes for a,b,_ in edges)
    dot=['digraph Atlas {','graph [bgcolor="transparent", rankdir='+directions[header]+', margin=0.07, nodesep=0.36, ranksep=0.44];',
        'node [fontname="DejaVu Sans", fontsize=11, color="#23738b", style=filled, fillcolor="#e8f4f7", fontcolor="#12304a", margin=0.14];',
        'edge [fontname="DejaVu Sans", fontsize=10, color="#345566", fontcolor="#345566"];']
    for name,(label,shape) in nodes.items():dot.append(f'{name} [shape={shape},label={q(label)}];')
    for a,b,label in edges:dot.append(f'{a} -> {b}'+(f' [label={q(label)}]' if label else '')+';')
    dot.append('}')
    svg=subprocess.check_output(['dot','-Tsvg'],input='\n'.join(dot).encode())
    assert b'<svg' in svg and b'<script' not in svg
    return base64.b64encode(svg).decode()

def render(source,output,*,volume,addendum=False,base_pdf=None):
    if addendum:
        assert base_pdf and volume=='system'
        text=source.read_text()
        start=text.rfind('\n# Entwicklungsnachtrag:')
        if start<0:raise ValueError('Last addendum heading not found')
        md=text[start+1:]
        prior=fitz.open(base_pdf);offset=len(prior)
        # Only append a new last chapter to an already matching predecessor.
        old_headings=re.findall(r'^# (?!#)(.+)$',text[:start],re.M)
        # A previous addendum may end with H2/H3 bookmarks. The final
        # level-1 bookmark, not its final descendant, identifies the chapter.
        prior_chapters=[entry for entry in prior.get_toc() if entry[0]==1]
        if not old_headings or not prior_chapters or prior_chapters[-1][1]!=old_headings[-1]:
            raise ValueError('Predecessor PDF does not end at the previous source chapter')
        # Exact known number of previous diagrams from the previous source prefix.
        prev_count=text[:start].count('```mermaid\n')
        # Original renderer counts every Mermaid block; verify against caller.
        body=subprocess.check_output(['pandoc','-f','gfm','-t','html5','--wrap=none'],input=md,text=True)
    else:
        assert volume=='c' and base_pdf is None
        offset=prev_count=0;prior=None
        body=subprocess.check_output(['pandoc','-f','gfm','-t','html5','--wrap=none',str(source)],text=True)
        pos=body.index('<h1 id="vorwort">')
        cover=body[:pos].strip()
        if cover.endswith('<hr />'):cover=cover[:-6]
        body='<section class="cover"><p class="eyebrow">Atlas C · Entwicklungsedition</p>'+cover+'<p class="stamp">Atlas16 • Dokumentstand Atlas C · vor Release 1.0</p></section>'+body[pos:]
    count=prev_count
    def figure(m):
        nonlocal count
        count+=1
        raw=html.unescape(m[1])
        return f'<figure><img alt="Diagramm {count}" src="data:image/svg+xml;base64,{diagram(raw)}"><figcaption>Diagramm {count}</figcaption></figure>'
    body=MERMAID.sub(figure,body)
    assert 'class="mermaid"' not in body and count>prev_count
    # Relative source refs are clickable, but never fetched by rendering.
    def href(m):
        url=html.unescape(m[1])
        if url.startswith('#') or urlparse(url).scheme:return m[0]
        from urllib.parse import urljoin
        return 'href="'+html.escape(urljoin('https://github.com/natalnetwork/atlas-16/blob/atlas16-development/Doc/',url),quote=True)+'"'
    body=re.sub(r'href="([^"]+)"',href,body)
    label='ATLAS16 · '+('SYSTEMBUCH' if volume=='system' else 'ATLAS C')
    title='Atlas16 – Lehrbuch und Bauanleitung' if volume=='system' else 'Atlas C – Programmieren von Anfang an'
    extra=EXTRA_CSS.replace('var(--book-header)',q(label))
    if addendum:
        extra+='@page {counter-increment:page;} @page:first {counter-reset:page '+str(offset)+';} h1:first-child {break-before:auto;}'
    else:
        extra+='p {margin-bottom:2.3mm;} pre {margin:2.5mm 0;padding:2.2mm 2.6mm;} figure img {max-height:100mm;} h2 {margin-top:5.5mm;}'
    # Render only trusted generated data: disallow all network and all
    # local paths beyond the source directory.
    def fetch(url):
        u=urlparse(url)
        if u.scheme=='data':return default_url_fetcher(url)
        if u.scheme=='file':
            path=Path(unquote(u.path)).resolve()
            if source.parent.resolve() in path.parents:return default_url_fetcher(url)
        raise ValueError(f'Unsupported PDF asset {u.scheme}')
    page='<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="author" content="Sebastian Schwiebert"><title>'+html.escape(title)+'</title><style>'+CSS+extra+'</style></head><body>'+body+'</body></html>'
    pdf=HTML(string=page,base_url=source.parent.as_uri()+'/',url_fetcher=fetch).write_pdf()
    if prior:
        with fitz.open(stream=pdf,filetype='pdf') as extra_doc:
            headings=extra_doc.get_toc()
            old_toc=prior.get_toc(simple=False)
            prior.insert_pdf(extra_doc)
            # Retain exact original destinations and append the new section.
            for level,title,page in headings:
                old_toc.append([level,title,page+offset])
            prior.set_toc(old_toc)
            prior.save(output,garbage=0)
            print(f'PASS append {len(extra_doc)} pages, {count-prev_count} diagrams; {len(prior)} total')
        prior.close()
    else:
        output.write_bytes(pdf)
        with fitz.open(output) as doc:print(f'PASS offline C volume {len(doc)} pages, {count} diagrams')
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--source',type=Path,required=True);a.add_argument('--output',type=Path,required=True);a.add_argument('--volume',choices=('system','c'),required=True);a.add_argument('--base-pdf',type=Path);args=a.parse_args()
    render(args.source.resolve(),args.output.resolve(),volume=args.volume,addendum=args.base_pdf is not None,base_pdf=args.base_pdf)
