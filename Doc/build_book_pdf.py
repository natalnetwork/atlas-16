#!/usr/bin/env python3
"""Render the complete Atlas16 textbook to paginated PDF with SVG figures.

Requires pandoc, Playwright (Python), Chromium, and Mermaid's local browser
bundle (e.g. npm install mermaid@11.4.1). No browser network needed. Relative
code references become repository links; diagrams are rendered before print.
Run from any directory; see Doc/PDF_BUILD.md.
"""
import argparse
import html
import json
from pathlib import Path
import subprocess
import tempfile
from urllib.parse import unquote
import fitz
from playwright.sync_api import sync_playwright

DOC=Path(__file__).resolve().parent
CSS=r"""
@page {size:A4; margin:18mm 17mm 19mm;}
@page wide {size:A4 landscape; margin:15mm 17mm 16mm;}
* {box-sizing:border-box;}
body {margin:0;color:#142637;font:10.3pt/1.53 "Noto Serif","DejaVu Serif",serif; overflow-wrap:anywhere;}
h1,h2,h3,h4 {font-family:"Noto Sans","DejaVu Sans",sans-serif;font-weight:700;color:#12304a; line-height:1.24;break-after:avoid; page-break-after:avoid;}
h1 {font-size:23pt;margin:0 0 7mm;padding-bottom:3mm;border-bottom:1.2pt solid #14758a;}
h1:not(:first-child) {break-before:page;}
h2 {font-size:16pt;margin:7mm 0 3mm;color:#126579;}
h3 {font-size:12.3pt;margin:5mm 0 2mm;}
h4 {font-size:11pt;margin:4mm 0 1.5mm;}
p {margin:0 0 2.8mm;orphans:3;widows:3;}
ul,ol {margin:2mm 0 3.2mm;padding-left:6mm;}
li {margin:0.6mm 0;}
a {color:#116e84;text-decoration:none;}
strong {font-weight:700;}
blockquote {margin:3mm 0;padding:2.5mm 4mm;border-left:3pt solid #168299;background:#eff6f8;break-inside:avoid;}
blockquote p:last-child {margin:0;}
hr {border:0;border-top:0.6pt solid #b0c1ca;margin:4mm 0;}
code {font:0.89em/1.35 "DejaVu Sans Mono",monospace;color:#164b64;}
pre {white-space:pre-wrap;overflow-wrap:anywhere;font:8.1pt/1.35 "DejaVu Sans Mono",monospace;
 background:#f3f6f7;border:0.5pt solid #ccd8dc;border-radius:3px;padding:2.6mm 3mm;margin:3mm 0;tab-size:4;break-inside:auto;}
pre code {font:inherit;color:#12304a;}
pre.ascii {white-space:pre;overflow-wrap:normal;break-inside:avoid;}
table {width:100%;border-collapse:collapse;font:8.7pt/1.32 "Noto Sans","DejaVu Sans",sans-serif;margin:3mm 0 5mm;}
thead {display:table-header-group;}
th {background:#12304a;color:white;text-align:left;}
th,td {padding:1.7mm 1.6mm;border:0.5pt solid #bacbd4;vertical-align:top;overflow-wrap:anywhere;}
tbody tr:nth-child(even) {background:#f0f5f7;}
tr {break-inside:avoid;}
figcaption {font:8.5pt/1.35 "Noto Sans","DejaVu Sans",sans-serif;color:#345566;text-align:center;margin:2mm 0 0;}
/* Pandoc GFM can emit bare p > img instead of figure. Without this
   rule a new full-resolution raster silently shrinks the entire print. */
img {max-width:100%;height:auto;}
figure {margin:4mm 0;break-inside:avoid;text-align:center;}
figure svg, figure img {display:block;margin:auto;max-width:100%;max-height:216mm;object-fit:contain;}
figure.wide {page:wide;break-before:page;break-after:page; margin:0;min-height:145mm;display:flex;flex-direction:column;justify-content:center;align-items:center;}
figure.wide svg,figure.wide img {max-height:160mm;}
.cover {min-height:250mm;border-top:7mm solid #0f5268;padding:16mm 0 0;break-after:page;}
.cover .eyebrow {color:#14758a;font:700 11pt/1.3 "Noto Sans",sans-serif;letter-spacing:1.5pt;text-transform:uppercase;}
.cover h1 {font-size:34pt;border:0;line-height:1.12;margin:18mm 0 6mm;break-before:auto;}
.cover h3 {font-size:19pt;font-weight:400;color:#126579;}
.cover .stamp {border-top:0.8pt solid #14758a;padding-top:5mm;margin-top:8mm;color:#425b6b;font:10pt/1.45 "Noto Sans",sans-serif;}
.cover blockquote {margin-top:7mm;}
.toc-page {float:right;font:9pt/1.5 "Noto Sans",sans-serif;color:#345566;font-weight:600;min-width:8mm;text-align:right;}
"""
RENDER=r"""async () => {
    mermaid.initialize({startOnLoad:false, securityLevel:'strict', theme:'base',
      themeVariables:{fontFamily:'DejaVu Sans, sans-serif',fontSize:'16px',primaryColor:'#e8f4f7',
        primaryTextColor:'#12304a',primaryBorderColor:'#23738b',lineColor:'#345566',
        secondaryColor:'#e8edf4',tertiaryColor:'#f6f8f9',clusterBkg:'#f3f7f9',clusterBorder:'#9bb8c8',
        noteBkgColor:'#fff5d8',noteTextColor:'#12304a'},
      flowchart:{htmlLabels:false,curve:'linear',nodeSpacing:28,rankSpacing:32},
      sequence:{useMaxWidth:false,diagramMarginX:10,diagramMarginY:10},
      state:{useMaxWidth:false}
    });
    let count=0, stats=[], errors=[];
    const blocks=[...document.querySelectorAll('pre.mermaid')];
    const headings=[...document.querySelectorAll('h1,h2,h3,h4')];
    const headingFor = pre => headings.filter(h=>h.compareDocumentPosition(pre)&Node.DOCUMENT_POSITION_FOLLOWING).at(-1)?.textContent || '';
    function geometry(svg){const b=svg.viewBox.baseVal;return [b.width,b.height]}
    function pick(w,h) {
      // fit portrait body or a dedicated landscape page, without upscaling
      let p=Math.min(1,665/w,805/h),l=Math.min(1,985/w,590/h);
      const wide=p<0.82&&l>p*1.12;return {scale:wide?l:p,wide};
    }
    for (const pre of blocks) {
      count++;let source=pre.textContent.replace(/\\n/g,'<br/>');
      let heading=headingFor(pre);
      try {
        const [svg1] = await (async()=>{const {svg}=await mermaid.render('atlasDiagram'+count,source);let div=document.createElement('div');div.innerHTML=svg;return [div.firstElementChild]})();
        let chosen=svg1,[w,h]=geometry(chosen),fit=pick(w,h),variant='source';
        if (fit.scale<0.82&&/^(flowchart|graph) LR\b/.test(source)) {
          try {
            const {svg}=await mermaid.render('atlasAlt'+count,source.replace(/^(flowchart|graph) LR\b/,'$1 TB'));
            let d=document.createElement('div');d.innerHTML=svg;let alt=d.firstElementChild,[aw,ah]=geometry(alt),af=pick(aw,ah);
            if(af.scale>fit.scale){chosen=alt;w=aw;h=ah;fit=af;variant='TB layout';}
          }catch(e){/* source still validated; alternate merely optional */}
        }
        if(!(w>0&&h>0))throw Error('invalid SVG dimensions');
        chosen.removeAttribute('style');chosen.setAttribute('width',w);chosen.setAttribute('height',h);
        let fig=document.createElement('figure');fig.className='diagram'+(fit.wide?' wide':'');fig.dataset.diagram=String(count);
        fig.appendChild(chosen);let cap=document.createElement('figcaption');cap.textContent='Diagramm '+count+' · '+heading;fig.appendChild(cap);pre.replaceWith(fig);
        stats.push({n:count,heading,w,h,scale:fit.scale,wide:fit.wide,variant});
      }catch(e){errors.push({n:count,heading,error:String(e),source});}
    }
    return {stats,errors};
}"""
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium",required=True,type=Path)
    parser.add_argument("--mermaid",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--ref",default="atlas16-development",help="GitHub ref for relative source links")
    parser.add_argument("--volume",choices=("system","basic","c"),default="system",help="Cover and header identity; system default unchanged")
    parser.add_argument("--source",type=Path,default=DOC/"hack_plus_lehrbuch.md")
    args=parser.parse_args()
    source=args.source.resolve()
    basic=args.volume=="basic"
    if args.volume=="c":
        volume_label="Atlas C"
        page_title="Atlas C – Programmieren von Anfang an"
        subject="Atlas C – eigenständige Entwicklungsedition"
        header_label="ATLAS16 · ATLAS C"
    else:
        volume_label="Atlas BASIC" if basic else "Systembuch"
        page_title="Atlas BASIC – Programmieren von Anfang an" if basic else "Atlas16 – Lehrbuch und Bauanleitung"
        subject="Atlas BASIC – eigenständige Entwicklungsedition" if basic else "Atlas16 Systembuch – Entwicklungsedition"
        header_label="ATLAS16 · ATLAS BASIC" if basic else "ATLAS16 · SYSTEMBUCH"
    # BASIC uses literal dollar-suffix string names, not TeX delimiters.
    dialect="gfm-tex_math_dollars-tex_math_gfm" if basic else "gfm"
    body=subprocess.check_output(["pandoc","-f",dialect,"-t","html5","--wrap=none",str(source)],text=True)
    # First section forms a title page, retaining all original text and attribution.
    pos=body.index('<h1 id="vorwort">')
    cover=body[:pos].strip()
    if cover.endswith("<hr />"):cover=cover[:-6]
    cover=f'<section class="cover"><p class="eyebrow">{volume_label} · Entwicklungsedition</p>'+cover+f'<p class="stamp">Atlas16 • Dokumentstand {html.escape(args.ref[:12])} • {volume_label} vor Release 1.0</p></section>'
    page_html='<!doctype html><html lang="de"><head><meta charset="UTF-8"><title>'+html.escape(page_title)+'</title><style>'+CSS+'</style></head><body>'+cover+body[pos:]+'</body></html>'
    out=args.output.resolve();out.parent.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(args.chromium.resolve()),args=["--no-sandbox","--disable-dev-shm-usage","--allow-file-access-from-files"])
        page=browser.new_page(viewport={"width":1000,"height":1200})
        page.route("http**",lambda route:route.abort())
        # Work from the actual source folder, so SVG figures resolve offline.
        with tempfile.NamedTemporaryFile(prefix=".atlas16-pdf-render-",suffix=".html",dir=source.parent,delete=False) as f:
            tmp=Path(f.name)
        try:
            tmp.write_text(page_html,encoding="utf-8")
            page.goto(tmp.as_uri(),wait_until="load")
            page.add_script_tag(path=str(args.mermaid.resolve()))
            page.evaluate("document.fonts.ready")
            report=page.evaluate(RENDER)
            print(json.dumps(report,ensure_ascii=False,indent=2))
            if report["errors"]:raise RuntimeError("Mermaid blocks failed to render")
            report["figures"]=page.evaluate("""() => [...document.querySelectorAll('img')].map((x,i)=>({src:x.getAttribute('src'),width:x.naturalWidth,height:x.naturalHeight}))""")
            if any(not x['width'] or not x['height'] for x in report["figures"]):raise RuntimeError("Missing embedded figure")
            # Link source paths against the repository; image files stay local
            # and are embedded by the Chromium print engine.
            page.evaluate(r"""({ref})=>{for(let a of document.querySelectorAll('a[href]')){
              const h=a.getAttribute('href');
              if(h.startsWith('#')||/^[a-zA-Z][a-zA-Z+.-]*:/.test(h))continue;
              const p=new URL(h,'https://github.com/natalnetwork/atlas-16/blob/'+ref+'/Doc/');
              a.href=p.href;
            }
            for(let pre of document.querySelectorAll('pre:not(.mermaid)')){
              if(/[─│┌┐└┘├┤┬┴┼▼►←→↑↓]/.test(pre.textContent)){
                let n=Math.max(...pre.textContent.split('\n').map(l=>l.length));
                if(n<=100){pre.classList.add('ascii');if(n>84)pre.style.fontSize=(8.1*84/n)+'pt';}
              }
            }}""",{"ref":args.ref})
            page.emulate_media(media="print")
            def print_book():
                page.pdf(path=str(out),print_background=True,prefer_css_page_size=True,scale=0.90,display_header_footer=True,
                    header_template=f'<div style="font:8px Arial;color:#4a6575;width:100%;margin:0 17mm;text-align:right;">{header_label}</div>',
                    footer_template='<div style="font:8px Arial;color:#4a6575;width:100%;margin:0 17mm;display:flex;justify-content:space-between"><span>Entwicklungsedition · vor Version 1.0</span><span class="pageNumber"></span></div>',
                    margin={"top":"18mm","bottom":"19mm","left":"17mm","right":"17mm"},outline=True,tagged=True)
            print_book()
            # Fill page numbers from the actual named PDF destinations,
            # then print again. Recheck that pagination remained stable.
            def destinations():
                with fitz.open(out) as pdf:
                    return {unquote(link['nameddest']):link['page']+1 for p in pdf for link in p.get_links()
                        if link.get('nameddest') and link.get('page',-1)>=0}
            for _ in range(3):
                dest=destinations()
                page.evaluate("""dest=>{for(let a of document.querySelectorAll('li > a[href^="#"]')){
                    let key=decodeURIComponent(a.getAttribute('href').substring(1));
                    if(!(key in dest))continue;
                    let span=a.nextElementSibling;
                    if(!span?.classList.contains('toc-page')){span=document.createElement('span');span.className='toc-page';a.after(span);}
                    span.textContent=dest[key];
                }}""",dest)
                print_book()
                if destinations()==dest:break
            else:raise RuntimeError("TOC pagination did not stabilize")
            # Chromium can duplicate heading text in bookmarks when a
            # named anchor is present; set the actual DOM title in place.
            titles=page.evaluate("() => [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].map(h=>h.textContent.trim())")
            with fitz.open(out) as pdf:
                toc=pdf.get_toc(simple=False)
                if len(toc)!=len(titles):raise RuntimeError("PDF outline count mismatch")
                for i,(entry,title) in enumerate(zip(toc,titles)):
                    # Change only title, retain the original destination.
                    if entry[1]!=title:pdf.set_toc_item(i,title=title)
                meta=pdf.metadata;meta["author"]="Sebastian Schwiebert";meta["subject"]=subject;pdf.set_metadata(meta)
                pdf.saveIncr()
            report["toc_destinations"]=destinations()
            out.with_suffix(".render.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
        finally:
            tmp.unlink(missing_ok=True)
            browser.close()
if __name__=="__main__":main()
