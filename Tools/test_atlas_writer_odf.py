"""AWD1/ODF reference, full model and adversarial interchange tests."""
import argparse,io,json,struct,tempfile,zipfile,subprocess,os,sys,hashlib,warnings,random
from pathlib import Path
from PIL import Image
if os.environ.get("ATLAS_WRITER_ODF_SOURCE"):
    import importlib.util
    spec=importlib.util.spec_from_file_location("atlas_writer_odf",os.environ["ATLAS_WRITER_ODF_SOURCE"])
    mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
from atlas_writer_odf import (Style,Text,Picture,Paragraph,Document,encode_awd,decode_awd,
    export_odt,import_odt,picture_from_bytes,UnsupportedDocument,DocumentError,ODT_MIME,NS,canonical,FONTS,ALIGN)
def image(kind):
    im=Image.new("RGB",(24,16),(220,245,210))
    for y in range(16):
        for x in range(24):
            if (x+y)%3==0:im.putpixel((x,y),(30,70,130))
    b=io.BytesIO();im.save(b,kind);return b.getvalue()
def document():
    a=Style("FreeSans",24,True,False,False);b=Style("FreeMono",20,False,True,False);c=Style("FreeSerif",28,False,False,True)
    p=picture_from_bytes(image("JPEG"),2400,1600,"JPEG example")
    q=picture_from_bytes(image("BMP"),1800,1200,"BMP example")
    return Document((1800,2200,2000,2000),(Paragraph("left",(2500,5000),(
        Text(a,"Atlas16 • Dokumententest"),Text(b,"\tSpalte 2  \nEinrückung:  äöü"),p,Text(c," Ende"))),
        Paragraph("center",(),(Text(c,"Zentrierte Überschrift"),)),
        Paragraph("right",(),(q,Text(a,"  Rechts "))),
        Paragraph("justify",(3500,), (Text(b,"Blocksatz mit \tTabulator und mehreren Wörtern."),)),
        Paragraph("left",(),())))
def modify(raw,name,fn):
    out=io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(raw)) as src,zipfile.ZipFile(out,"w") as dst:
        for i in src.infolist():dst.writestr(i,fn(src.read(i)) if i.filename==name else src.read(i))
    return out.getvalue()
def add(raw,name,data):
    out=io.BytesIO(raw)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore",UserWarning)
        with zipfile.ZipFile(out,"a") as z:z.writestr(name,data)
    return out.getvalue()
def expect_bad(fn,label):
    try:fn()
    except (DocumentError,UnsupportedDocument):pass
    else:raise AssertionError(label)
def large_png():
    b=io.BytesIO();Image.new("RGB",(2049,1)).save(b,"PNG");return b.getvalue()
def compare_office(a,b):
    # LibreOffice's twip quantization can differ by one hundredth mm.
    # Prove exact run text/style and image content, bound every dimension.
    errors=[abs(x-y) for x,y in zip(a.margins,b.margins)]
    assert len(a.paragraphs)==len(b.paragraphs)
    for p,q in zip(a.paragraphs,b.paragraphs):
        assert p.alignment==q.alignment and len(p.tabs)==len(q.tabs) and len(p.items)==len(q.items)
        errors.extend(abs(x-y) for x,y in zip(p.tabs,q.tabs))
        for x,y in zip(p.items,q.items):
            assert type(x)==type(y)
            if isinstance(x,Text):assert x==y,(x,y)
            else:
                assert (x.mime,x.data,x.description)==(y.mime,y.data,y.description)
                errors.extend((abs(x.width-y.width),abs(x.height-y.height)))
    assert max(errors)<=2,errors
    return max(errors)
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path);p.add_argument("--office",action="store_true");p.add_argument("--schema",type=Path);p.add_argument("--font-dir",type=Path);p.add_argument("--report",type=Path);a=p.parse_args()
    d=document();raw=encode_awd(d);assert raw[:4]==b"AWD1" and decode_awd(raw)==d
    # Independent first paragraph/header byte check (not another encoder).
    assert struct.unpack_from("<4s6H",raw)==(b"AWD1",1,1800,2200,2000,2000,5)
    assert struct.unpack_from("<BBH2H",raw,16)==(0,2,4,2500,5000)
    assert export_odt(d)==export_odt(d)
    odt=export_odt(d);assert import_odt(odt)==d
    with zipfile.ZipFile(io.BytesIO(odt)) as z:
        assert z.infolist()[0].filename=="mimetype" and z.infolist()[0].compress_type==zipfile.ZIP_STORED
        assert z.read("mimetype")==ODT_MIME.encode()
        assert len([n for n in z.namelist() if n.startswith("Pictures/")])==2
        content=z.read("content.xml")
        assert b"text:tab" in content and b"text:line-break" in content and b"text:style-name" in content
    cases={
       "truncated-model":lambda:decode_awd(raw[:-1]),"trailing-model":lambda:decode_awd(raw+b"x"),
       "bad-magic":lambda:decode_awd(b"AAA1"+raw[4:]),
       "invalid-tab":lambda:encode_awd(Document(d.margins,(Paragraph("left",(12,12),()),))),
       "invalid-control":lambda:encode_awd(Document(d.margins,(Paragraph("left",(),(Text(Style(),"hello\x01"),)),))),
       "wrong-font":lambda:encode_awd(Document(d.margins,(Paragraph("left",(),(Text(Style("Arial"),"x"),)),))),
       "truncated-zip":lambda:import_odt(odt[:-9]),
       "duplicate-entry":lambda:import_odt(add(odt,"content.xml",b"x")),
       "path-traversal":lambda:import_odt(add(odt,"../outside",b"x")),
       "external-entity":lambda:import_odt(modify(odt,"content.xml",lambda b:b.replace(b"?>",b"?><!DOCTYPE a [<!ENTITY x SYSTEM 'file:///etc/passwd'>]>",1))),
       "style-unsupported":lambda:import_odt(modify(odt,"content.xml",lambda b:b.replace(b'fo:text-align="left"',b'fo:text-align="left" fo:margin-left="1cm"',1))),
       "external-image":lambda:import_odt(modify(odt,"content.xml",lambda b:b.replace(b'xlink:href="Pictures/',b'xlink:href="https://invalid.example/',1))),
       "script":lambda:import_odt(add(odt,"Scripts/script.py",b"print(1)")),
       "different-mime":lambda:import_odt(modify(odt,"mimetype",lambda b:b"application/zip")),
       "hidden-element":lambda:import_odt(modify(odt,"content.xml",lambda b:b.replace(b"</text:p>",b"<text:page-number/> </text:p>",1))),
       "bad-image":lambda:picture_from_bytes(b"not an image",100,100,""),
       "oversize":lambda:import_odt(add(odt,"content2.xml",b"x"*(5*1024*1024))),
       "expanded-spaces":lambda:import_odt(modify(odt,"content.xml",lambda b:b.replace(b"</text:span>",b'<text:s text:c="65535"/><text:s text:c="65535"/></text:span>',1))),
       "unknown-font":lambda:import_odt(modify(odt,"content.xml",lambda b:b.replace(b'style:font-name="FreeSans"',b'style:font-name="Arial"',1))),
       "unknown-underline":lambda:import_odt(modify(odt,"content.xml",lambda b:b.replace(b'style:text-underline-style="solid"',b'style:text-underline-style="dash"',1))),
       "script-in-body":lambda:import_odt(modify(odt,"content.xml",lambda b:b.replace(b"<office:body>",b"<office:scripts><text:p>script</text:p></office:scripts><office:body>",1))),
       "bad-page":lambda:import_odt(modify(odt,"styles.xml",lambda b:b.replace(b'fo:page-width="21.000cm"',b'fo:page-width="20.000cm"',1))),
       "unsupported-script":lambda:encode_awd(Document(d.margins,(Paragraph("left",(),(Text(Style(),"漢字"),)),))),
       "space-overflow":lambda:import_odt(modify(odt,"content.xml",lambda b:b.replace(b'<text:s text:c="1"',b'<text:s text:c="99999999999999"',1))),
       "manifest-traversal":lambda:import_odt(modify(odt,"META-INF/manifest.xml",lambda b:b.replace(b'manifest:full-path="content.xml"',b'manifest:full-path="../content.xml"',1))),
       "malformed-image":lambda:import_odt(modify(odt,next(n for n in zipfile.ZipFile(io.BytesIO(odt)).namelist() if n.endswith(".png")),lambda b:b[:-7])),
       "oversized-image":lambda:picture_from_bytes(large_png(),100,100,""),
       "harmless-dtd":lambda:import_odt(modify(odt,"content.xml",lambda b:b.replace(b"?>",b"?><!DOCTYPE a>",1))),
       "duplicate-identical":lambda:import_odt(add(odt,"content.xml",content)),
       "explicit-master-page":lambda:import_odt(modify(odt,"content.xml",lambda b:b.replace(b'style:parent-style-name="Standard"',b'style:parent-style-name="Standard" style:master-page-name="Standard"',1))),
       "rotated-image":lambda:import_odt(modify(odt,"content.xml",lambda b:b.replace(b'text:anchor-type="as-char"',b'text:anchor-type="as-char" draw:transform="rotate(0.5)"',1))),
       "unsupported-description":lambda:encode_awd(Document(d.margins,(Paragraph("left",(),(Picture("image/jpeg",image("JPEG"),1000,1000,"漢字"),)),))),
       "unmanifested-meta":lambda:import_odt(add(odt,"meta.xml",b"<meta/>")),
       "wrong-image-mime":lambda:import_odt(modify(odt,next(n for n in zipfile.ZipFile(io.BytesIO(odt)).namelist() if n.endswith(".png")),lambda b:image("JPEG"))),
       "explicit-page-break":lambda:import_odt(modify(odt,"content.xml",lambda b:b.replace(b'fo:text-align="left"',b'fo:text-align="left" fo:break-before="page"',1))),
    }
    for name,fn in cases.items():expect_bad(fn,name)
    rng=random.Random(1616)
    for i in range(120):
        paragraphs=[];margins=tuple(rng.randrange(500,5001) for _ in range(4))
        for _ in range(rng.randrange(1,7)):
            items=[]
            for _ in range(rng.randrange(5)):
                s=Style(rng.choice(FONTS),rng.randrange(12,145),*(bool(rng.randrange(2)) for _ in range(3)))
                text="".join(rng.choice("ABC012 äöüéãç•\t\n ") for _ in range(rng.randrange(1,90)))
                items.append(Text(s,text))
            tabs=tuple(sorted(rng.sample(range(1,21000-margins[0]-margins[1]),rng.randrange(5))))
            paragraphs.append(Paragraph(rng.choice(ALIGN),tabs,tuple(items)))
        v=canonical(Document(margins,tuple(paragraphs)))
        binary=encode_awd(v);package=export_odt(v)
        assert decode_awd(binary)==v and import_odt(package)==v and encode_awd(import_odt(package))==binary
    print(f"PASS AWD1 and ODT exact roundtrip; 120 seeded document models; {len(cases)} malformed/unsupported cases rejected")
    report={"scope":"host reference only, no native renderer/HPS/physical media",
      "negative_cases":list(cases),"random_exact_models":120,"own_exact":True,"model_bytes":len(raw),"odt_bytes":len(odt),
      "model_sha256":hashlib.sha256(raw).hexdigest(),"odt_sha256":hashlib.sha256(odt).hexdigest()}
    if a.schema:
        from lxml import etree
        with zipfile.ZipFile(io.BytesIO(odt)) as z:
            for n,schema in (("content.xml","OpenDocument-v1.2-os-schema.rng"),("styles.xml","OpenDocument-v1.2-os-schema.rng"),("META-INF/manifest.xml","OpenDocument-v1.2-os-manifest-schema.rng")):
                path=a.schema/schema
                validator=etree.RelaxNG(etree.parse(str(path)))
                assert validator.validate(etree.fromstring(z.read(n))),validator.error_log
        report["oasis_schema_checks"]=3
        print("PASS three official OASIS 1.2 RelaxNG schema checks")
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);source=root/"demo.odt";target=root/"demo.awd";source.write_bytes(odt);target.write_bytes(b"untouched")
        cmd=[sys.executable,str(Path(__file__).with_name("atlas_writer_odf.py")),"import-odt",str(source),str(target)]
        r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode and target.read_bytes()==b"untouched" and source.read_bytes()==odt
        target.unlink();subprocess.run(cmd,check=True);assert target.read_bytes()==raw
        source.unlink();subprocess.run([sys.executable,str(Path(__file__).with_name("atlas_writer_odf.py")),"export-odt",str(target),str(source)],check=True)
        assert source.read_bytes()==odt
        print("PASS CLI explicit create-only roundtrip, existing file untouched")
    if a.out:
        a.out.mkdir(parents=True,exist_ok=True)
        (a.out/"AtlasWriter-Demo.odt").write_bytes(odt);(a.out/"AtlasWriter-Demo.awd").write_bytes(raw)
    if a.office:
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);src=root/"in";dst=root/"out";src.mkdir();dst.mkdir()
            (src/"AtlasWriter-Demo.odt").write_bytes(odt)
            cmd=["soffice","-env:UserInstallation="+(root/"lo").as_uri(),"--headless","--convert-to","odt:writer8","--outdir",str(dst),str(src/"AtlasWriter-Demo.odt")]
            env=dict(os.environ,XDG_CACHE_HOME=str(root/"cache"))
            if a.font_dir:
                fc=root/"fonts.conf";fc.write_text('<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd"><fontconfig><dir>'+str(a.font_dir.resolve())+'</dir><cachedir>'+str(root/"fc-cache")+'</cachedir></fontconfig>')
                env["FONTCONFIG_FILE"]=str(fc)
            r=subprocess.run(cmd,capture_output=True,text=True,timeout=60,env=env);assert r.returncode==0,r.stderr
            saved=(dst/"AtlasWriter-Demo.odt").read_bytes()
            delta=compare_office(d,import_odt(saved))
            print(f"PASS actual LibreOffice re-save exact text/styles/image bytes, max spacing delta {delta}/100 mm")
            report.update({"office_resave":True,"office_max_delta_0_01mm":delta,"office_exact_text_styles_image_bytes":True,"resaved_sha256":hashlib.sha256(saved).hexdigest()})
            if a.out:(a.out/"AtlasWriter-LibreOffice.odt").write_bytes(saved)
            pdf=root/"pdf";pdf.mkdir()
            r=subprocess.run(["soffice","-env:UserInstallation="+(root/"lopdf").as_uri(),"--headless","--convert-to","pdf:writer_pdf_Export","--outdir",str(pdf),str(src/"AtlasWriter-Demo.odt")],capture_output=True,text=True,timeout=60,env=env)
            assert r.returncode==0,r.stderr
            import fitz
            rendered=(pdf/"AtlasWriter-Demo.pdf").read_bytes()
            with fitz.open(stream=rendered,filetype="pdf") as doc:
                assert len(doc)==1 and 594<doc[0].rect.width<596 and 841<doc[0].rect.height<843
                words=doc[0].get_text()
                for word in ("Atlas16","Dokumententest","Einrückung:","äöü","Zentrierte","Überschrift","Blocksatz","Tabulator","Wörtern."):assert word in words,(word,words)
                assert len(doc[0].get_images())==2
                report["office_pdf"]={"pages":1,"images":2,"fonts":[f[3] for f in doc[0].get_fonts()]}
                if a.out:
                    (a.out/"AtlasWriter-Demo.pdf").write_bytes(rendered)
                    doc[0].get_pixmap(matrix=fitz.Matrix(1,1)).save(a.out/"AtlasWriter-Demo.png")
            print("PASS LibreOffice rendered actual A4 page with two images and expected German text")
    if a.report:a.report.write_text(json.dumps(report,indent=2)+"\n")
if __name__=="__main__":main()
