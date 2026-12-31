#!/usr/bin/env python3
"""AtlasWriter bounded AWD1 model and ODF Text subset, host reference only.

No device, native renderer, external resource retrieval or automatic
replacement. Unknown document features fail rather than silently vanish.
"""
from dataclasses import dataclass
from decimal import Decimal,InvalidOperation,ROUND_HALF_UP
from pathlib import Path,PurePosixPath
import argparse,hashlib,io,re,stat,struct,unicodedata,zipfile,zlib,xml.etree.ElementTree as ET
from PIL import Image,UnidentifiedImageError

class DocumentError(ValueError):pass
class UnsupportedDocument(DocumentError):pass
ODT_MIME="application/vnd.oasis.opendocument.text"
NS={
 "office":"urn:oasis:names:tc:opendocument:xmlns:office:1.0",
 "style":"urn:oasis:names:tc:opendocument:xmlns:style:1.0",
 "text":"urn:oasis:names:tc:opendocument:xmlns:text:1.0",
 "fo":"urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0",
 "svg":"urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0",
 "draw":"urn:oasis:names:tc:opendocument:xmlns:drawing:1.0",
 "xlink":"http://www.w3.org/1999/xlink",
 "manifest":"urn:oasis:names:tc:opendocument:xmlns:manifest:1.0",
}
for prefix,uri in NS.items():ET.register_namespace(prefix,uri)
def q(s):
    p,n=s.split(":",1);return "{"+NS[p]+"}"+n
def attrs(values):return {q(k):str(v) for k,v in values.items()}
def element(n,**a):return ET.Element(q(n),attrs({k.replace("__",":").replace("_","-"):v for k,v in a.items()}))
def sub(p,n,**a):
    e=element(n,**a);p.append(e);return e
def get(e,k,default=None):return e.get(q(k),default)
def unsupported(why):raise UnsupportedDocument(why)
def require(cond,why):
    if not cond:raise DocumentError(why)
FONTS=("FreeSans","FreeMono","FreeSerif")
ALIGN=("left","center","right","justify")
MIMES=("image/jpeg","image/png")
MAX_DOC=4*1024*1024
MAX_IMAGE=2*1024*1024
MAX_TEXT=65535
MAX_XML=1024*1024
MAX_ZIP=8*1024*1024
MAX_TOTAL=12*1024*1024
@dataclass(frozen=True)
class Style:
    font:str="FreeSans"
    half_points:int=24
    bold:bool=False
    italic:bool=False
    underline:bool=False
@dataclass(frozen=True)
class Text:
    style:Style
    text:str
@dataclass(frozen=True)
class Picture:
    mime:str
    data:bytes
    width:int
    height:int
    description:str=""
@dataclass(frozen=True)
class Paragraph:
    alignment:str="left"
    tabs:tuple=()
    items:tuple=()
@dataclass(frozen=True)
class Document:
    margins:tuple=(2000,2000,2000,2000)
    paragraphs:tuple=(Paragraph(),)

def utf(text,limit):
    require(isinstance(text,str) and all(ch in "\t\n" or (ord(ch)>=32 and not unicodedata.category(ch).startswith("C")) for ch in text),"invalid document character")
    raw=text.encode("utf-8");require(len(raw)<=limit,"text length limit");return raw
def image_info(data):
    require(isinstance(data,bytes) and 0<len(data)<=MAX_IMAGE,"image data limit")
    try:
        with Image.open(io.BytesIO(data)) as im:
            require(im.format in ("JPEG","PNG","BMP"),"unsupported raster type")
            require(0<im.width<=2048 and 0<im.height<=2048,"image dimensions exceed 2048")
            require(getattr(im,"n_frames",1)==1,"animated image unsupported")
            fmt=im.format;im.verify()
        with Image.open(io.BytesIO(data)) as im:
            require(im.getexif().get(274,1)==1,"rotated EXIF image unsupported")
            im.load()
    except (OSError,ValueError,SyntaxError,struct.error,OverflowError,RuntimeError,Image.DecompressionBombError,UnidentifiedImageError) as e:
        if isinstance(e,DocumentError):raise
        raise DocumentError("invalid raster image") from e
    return fmt
def picture_from_bytes(data,width,height,description=""):
    fmt=image_info(data)
    if fmt=="BMP":
        with Image.open(io.BytesIO(data)) as im:
            out=io.BytesIO();im.convert("RGBA" if "A" in im.getbands() else "RGB").save(out,"PNG");data=out.getvalue()
        fmt="PNG";image_info(data)
    return Picture("image/jpeg" if fmt=="JPEG" else "image/png",data,width,height,description)
def checked_style(s):
    require(isinstance(s,Style) and s.font in FONTS and type(s.half_points) is int and 12<=s.half_points<=144
            and all(type(v) is bool for v in (s.bold,s.italic,s.underline)),"font/style outside supported subset")
def canonical(d):
    require(isinstance(d,Document) and isinstance(d.margins,tuple) and len(d.margins)==4
        and all(type(n) is int and 500<=n<=5000 for n in d.margins),"invalid page margins")
    require(isinstance(d.paragraphs,tuple) and 1<=len(d.paragraphs)<=256,"paragraph limit")
    paragraphs=[];total=images=items=image_bytes=0
    for p in d.paragraphs:
        require(isinstance(p,Paragraph) and p.alignment in ALIGN and isinstance(p.tabs,tuple) and len(p.tabs)<=16 and
                all(type(t) is int and 0<t<21000-d.margins[0]-d.margins[1] for t in p.tabs) and
                tuple(sorted(set(p.tabs)))==p.tabs and isinstance(p.items,tuple),"invalid paragraph/tab stops")
        result=[]
        for item in p.items:
            items+=1;require(items<=2048,"inline item limit")
            if isinstance(item,Text):
                checked_style(item.style);latin_text(item.text);raw=utf(item.text,MAX_TEXT);total+=len(raw);require(total<=MAX_TEXT,"document text limit")
                require(raw,"empty text run")
                if result and isinstance(result[-1],Text) and result[-1].style==item.style:
                    result[-1]=Text(item.style,result[-1].text+item.text)
                else:result.append(item)
            elif isinstance(item,Picture):
                images+=1;require(images<=16,"image count limit")
                require(isinstance(item.data,bytes),"image data must be bytes")
                image_bytes+=len(item.data);require(image_bytes<=MAX_DOC,"total image data exceeds 4 MiB")
                require(item.mime in MIMES and type(item.width) is int and type(item.height) is int and
                        0<item.width<=21000-d.margins[0]-d.margins[1] and 0<item.height<=29700-d.margins[2]-d.margins[3],"image placement outside page")
                latin_text(item.description);utf(item.description,512)
                require(image_info(item.data)==("JPEG" if item.mime==MIMES[0] else "PNG"),"image content/MIME mismatch")
                result.append(item)
            else:raise DocumentError("unknown inline item")
        paragraphs.append(Paragraph(p.alignment,p.tabs,tuple(result)))
    return Document(d.margins,tuple(paragraphs))

def encode_awd(d):
    d=canonical(d)
    out=bytearray(struct.pack("<4s6H",b"AWD1",1,*d.margins,len(d.paragraphs)))
    for p in d.paragraphs:
        out.extend(struct.pack("<BBH",ALIGN.index(p.alignment),len(p.tabs),len(p.items)))
        out.extend(struct.pack("<"+"H"*len(p.tabs),*p.tabs))
        for item in p.items:
            if isinstance(item,Text):
                raw=utf(item.text,MAX_TEXT);s=item.style;flags=int(s.bold)|int(s.italic)<<1|int(s.underline)<<2
                out.extend(struct.pack("<BBBBH",1,FONTS.index(s.font),s.half_points,flags,len(raw)));out.extend(raw)
            else:
                desc=utf(item.description,512)
                out.extend(struct.pack("<BBHHHI",2,MIMES.index(item.mime),item.width,item.height,len(desc),len(item.data)))
                out.extend(desc);out.extend(item.data)
            require(len(out)<=MAX_DOC,"AWD1 document exceeds 4 MiB")
    return bytes(out)
def decode_awd(data):
    require(isinstance(data,bytes) and 16<=len(data)<=MAX_DOC,"AWD1 size")
    pos=0
    def take(n):
        nonlocal pos
        require(n>=0 and pos+n<=len(data),"truncated AWD1")
        chunk=data[pos:pos+n];pos+=n;return chunk
    def unpack(fmt):return struct.unpack(fmt,take(struct.calcsize(fmt)))
    def string(n):
        try:return take(n).decode("utf-8","strict")
        except UnicodeDecodeError as e:raise DocumentError("invalid AWD1 UTF-8") from e
    magic,version,l,r,t,b,pc=unpack("<4s6H")
    require(magic==b"AWD1" and version==1 and 1<=pc<=256,"AWD1 header")
    paragraphs=[];count=0
    for _ in range(pc):
        al,tc,ic=unpack("<BBH");count+=ic
        require(al<len(ALIGN) and tc<=16 and count<=2048,"AWD1 paragraph bounds")
        tabs=unpack("<"+"H"*tc);items=[]
        for _ in range(ic):
            kind=take(1)[0]
            if kind==1:
                font,points,flags,n=unpack("<BBBH");require(font<len(FONTS) and flags<8 and n>0,"invalid text item")
                items.append(Text(Style(FONTS[font],points,bool(flags&1),bool(flags&2),bool(flags&4)),string(n)))
            elif kind==2:
                mime,w,h,dl,n=unpack("<BHHHI");require(mime<len(MIMES) and dl<=512 and n<=MAX_IMAGE,"invalid image item")
                desc=string(dl);items.append(Picture(MIMES[mime],take(n),w,h,desc))
            else:raise DocumentError("unknown AWD1 inline type")
        paragraphs.append(Paragraph(ALIGN[al],tabs,tuple(items)))
    require(pos==len(data),"trailing AWD1")
    d=Document((l,r,t,b),tuple(paragraphs));require(encode_awd(d)==data,"noncanonical AWD1")
    return d

def cm(n):return f"{Decimal(n)/1000:.3f}cm"
def points(n):return f"{Decimal(n)/2:g}pt"
def fonts(root):
    f=sub(root,"office:font-face-decls")
    for x in FONTS:sub(f,"style:font-face",style__name=x,svg__font_family=x)
def text_props(parent,s):
    return sub(parent,"style:text-properties",style__font_name=s.font,fo__font_size=points(s.half_points),
      fo__font_weight="bold" if s.bold else "normal",fo__font_style="italic" if s.italic else "normal",
      style__text_underline_style="solid" if s.underline else "none")
def styles_xml(d):
    root=element("office:document-styles",office__version="1.2");fonts(root)
    styles=sub(root,"office:styles");s=sub(styles,"style:style",style__name="Standard",style__family="paragraph")
    text_props(s,Style())
    auto=sub(root,"office:automatic-styles");p=sub(auto,"style:page-layout",style__name="PageA4")
    l,r,t,b=d.margins
    sub(p,"style:page-layout-properties",fo__page_width=cm(21000),fo__page_height=cm(29700),style__print_orientation="portrait",
        fo__margin_left=cm(l),fo__margin_right=cm(r),fo__margin_top=cm(t),fo__margin_bottom=cm(b))
    m=sub(root,"office:master-styles");sub(m,"style:master-page",style__name="Standard",style__page_layout_name="PageA4")
    return xml(root)
def xml(root):return ET.tostring(root,encoding="utf-8",xml_declaration=True,short_empty_elements=True)
def append_text(e,text):
    if not text:return
    if len(e):e[-1].tail=(e[-1].tail or "")+text
    else:e.text=(e.text or "")+text
def write_text(e,text):
    for part in re.findall(r" +|\n|\t|[^ \n\t]+",text):
        if part=="\n":sub(e,"text:line-break")
        elif part=="\t":sub(e,"text:tab")
        elif part.startswith(" "):sub(e,"text:s",text__c=len(part))
        else:append_text(e,part)
def export_odt(d):
    d=canonical(d);encode_awd(d)
    root=element("office:document-content",office__version="1.2");fonts(root)
    auto=sub(root,"office:automatic-styles");body=sub(root,"office:body");doc=sub(body,"office:text")
    pstyles={};tstyles={};images={};frame_count=0
    for para in d.paragraphs:
        key=(para.alignment,para.tabs)
        if key not in pstyles:
            name="P"+str(len(pstyles));pstyles[key]=name
            s=sub(auto,"style:style",style__name=name,style__family="paragraph",style__parent_style_name="Standard")
            pp=sub(s,"style:paragraph-properties",fo__text_align=para.alignment)
            tabs=sub(pp,"style:tab-stops")
            for t in para.tabs:sub(tabs,"style:tab-stop",style__position=cm(t),style__type="left")
        e=sub(doc,"text:p",text__style_name=pstyles[key])
        for item in para.items:
            if isinstance(item,Text):
                if item.style not in tstyles:
                    name="T"+str(len(tstyles));tstyles[item.style]=name
                    s=sub(auto,"style:style",style__name=name,style__family="text");text_props(s,item.style)
                span=sub(e,"text:span",text__style_name=tstyles[item.style]);write_text(span,item.text)
            else:
                frame_count+=1
                name="Pictures/"+hashlib.sha256(item.data).hexdigest()+(".jpg" if item.mime==MIMES[0] else ".png")
                images[name]=(item.mime,item.data)
                frame=sub(e,"draw:frame",draw__name=f"Image{frame_count}",text__anchor_type="as-char",
                          svg__width=cm(item.width),svg__height=cm(item.height))
                sub(frame,"draw:image",xlink__href=name,xlink__type="simple",xlink__show="embed",xlink__actuate="onLoad")
                if item.description:sub(frame,"svg:desc").text=item.description
    manifest=element("manifest:manifest",manifest__version="1.2")
    sub(manifest,"manifest:file-entry",manifest__full_path="/",manifest__media_type=ODT_MIME,manifest__version="1.2")
    for path in ("content.xml","styles.xml"):sub(manifest,"manifest:file-entry",manifest__full_path=path,manifest__media_type="text/xml")
    for path,(mime,_) in sorted(images.items()):sub(manifest,"manifest:file-entry",manifest__full_path=path,manifest__media_type=mime)
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w") as z:
        def add(name,data,compression=zipfile.ZIP_DEFLATED):
            i=zipfile.ZipInfo(name,(1980,1,1,0,0,0));i.compress_type=compression;i.external_attr=0o100644<<16
            z.writestr(i,data)
        add("mimetype",ODT_MIME.encode(),zipfile.ZIP_STORED)
        add("content.xml",xml(root));add("styles.xml",styles_xml(d));add("META-INF/manifest.xml",xml(manifest))
        for name,(_,data) in sorted(images.items()):add(name,data)
    result=out.getvalue();require(len(result)<=MAX_ZIP,"ODT package too large");return result

def archive(raw):
    require(isinstance(raw,bytes) and 22<=len(raw)<=MAX_ZIP,"ODT package size")
    data={};total=0
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            infos=z.infolist();require(1<=len(infos)<=80,"ODT entry count")
            first=infos[0]
            require(first.filename=="mimetype" and first.compress_type==zipfile.ZIP_STORED and not first.extra and first.header_offset==0,"ODT mimetype entry must be first and stored")
            for i in infos:
                name=i.filename;p=PurePosixPath(name.rstrip("/"))
                require(i.orig_filename==name,"NUL-truncated ZIP filename")
                require(name and len(name)<=200 and "\\" not in name and "\x00" not in name and not p.is_absolute()
                        and not any(x in (".","..") for x in p.parts) and str(p)==name.rstrip("/") and name not in data,"unsafe or duplicate ODT path")
                require(not i.flag_bits&1 and i.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED),"encrypted/unsupported ZIP entry")
                mode=i.external_attr>>16
                require(stat.S_IFMT(mode) in (0,stat.S_IFREG,stat.S_IFDIR),"nonregular ODT entry")
                if i.is_dir():
                    require(i.file_size==0 and name.startswith(("Pictures/","Configurations2/","Thumbnails/","META-INF/")),"unexpected ODT directory")
                else:
                    require(i.file_size<=MAX_IMAGE if name.startswith("Pictures/") else i.file_size<=MAX_XML,"ODT entry size limit")
                total+=i.file_size;require(total<=MAX_TOTAL,"ODT decompression limit")
                data[name]=z.read(i);require(len(data[name])==i.file_size,"ZIP entry length mismatch")
    except (zipfile.BadZipFile,RuntimeError,OSError,NotImplementedError,UnicodeDecodeError,zlib.error) as e:raise DocumentError("invalid ODT archive") from e
    require(data.get("mimetype")==ODT_MIME.encode() and all(x in data for x in ("content.xml","styles.xml","META-INF/manifest.xml")),"wrong or incomplete ODT package")
    for name in data:
        if name.endswith("/"):continue
        if name in ("mimetype","content.xml","styles.xml","META-INF/manifest.xml","meta.xml","settings.xml","manifest.rdf","Thumbnails/thumbnail.png"):continue
        if re.fullmatch(r"Pictures/[A-Za-z0-9_.-]+\.(?:jpg|jpeg|png|bmp)",name,re.I):continue
        unsupported("unsupported package member: "+name)
    return data
def parse_xml(raw):
    require(len(raw)<=MAX_XML,"XML size")
    try:s=raw.decode("utf-8-sig","strict")
    except UnicodeDecodeError as e:raise DocumentError("XML must be UTF-8") from e
    require(not re.search(r"<!\s*(DOCTYPE|ENTITY)",s,re.I),"XML DTD/entities forbidden")
    try:root=ET.fromstring(s)
    except ET.ParseError as e:raise DocumentError("invalid ODT XML") from e
    stack=[(root,0)];n=0
    while stack:
        node,depth=stack.pop();n+=1
        require(n<=16000 and depth<=40 and len(node.attrib)<=100,"ODT XML complexity")
        stack.extend((child,depth+1) for child in node)
    return root
def parse_length(value):
    m=re.fullmatch(r"([0-9]{1,6}(?:\.[0-9]{1,8})?)(cm|mm|in|pt)",value or "")
    if not m:unsupported("unsupported length: "+str(value))
    mul={"cm":1000,"mm":100,"in":2540,"pt":Decimal(2540)/72}[m[2]]
    return int((Decimal(m[1])*mul).to_integral_value(rounding=ROUND_HALF_UP))
def parse_size(value):
    m=re.fullmatch(r"(\d{1,3}(?:\.\d{1,3})?)pt",value or "")
    if not m:unsupported("unsupported font size: "+str(value))
    n=Decimal(m[1])*2
    if n!=n.to_integral_value() or not 12<=n<=144:unsupported("unsupported half-point font size")
    return int(n)
def only_attrs(e,names,extra=()):
    allowed={q(n) for n in (*names,*extra)}
    unknown=set(e.attrib)-allowed
    if unknown:unsupported("unsupported attributes on "+e.tag+": "+", ".join(sorted(unknown)))
def whitespace(e):
    if e.text and e.text.strip():unsupported("unexpected structural text")
    if any(c.tail and c.tail.strip() for c in e):unsupported("unexpected structural tail")
def manifest_check(data):
    root=parse_xml(data["META-INF/manifest.xml"]);require(root.tag==q("manifest:manifest"),"wrong manifest")
    paths={}
    for e in root:
        require(e.tag==q("manifest:file-entry") and not len(e),"unsupported encrypted/extended manifest")
        only_attrs(e,("manifest:full-path","manifest:media-type","manifest:version"))
        path=get(e,"manifest:full-path");mime=get(e,"manifest:media-type")
        require(path is not None and mime is not None and path not in paths,"duplicate/malformed manifest path")
        if path!="/":
            p=PurePosixPath(path.rstrip("/"));require(not p.is_absolute() and "\\" not in path and str(p)==path.rstrip("/") and ".." not in p.parts,"unsafe manifest path")
        paths[path]=mime
    require(paths.get("/")==ODT_MIME and paths.get("content.xml")=="text/xml" and paths.get("styles.xml")=="text/xml","manifest format")
    for name in data:
        if name not in ("mimetype","META-INF/manifest.xml") and not name.endswith("/"):
            require(name in paths,"unmanifested package member")
        if name.startswith("Pictures/") and not name.endswith("/"):
            require(paths.get(name) in (*MIMES,"image/bmp","image/x-ms-bmp"),"unmanifested image")
    for name in paths:
        if name!="/" and name not in data:raise DocumentError("manifest member missing")
    return paths

LOEXT="{urn:org:documentfoundation:names:experimental:office:xmlns:loext:1.0}"
def neutral_props(e,known,values):
    """Allow only listed properties; exact-neutral values where provided."""
    for k,v in e.attrib.items():
        name=next((p+":"+k[len(uri)+2:] for p,uri in NS.items() if k.startswith("{"+uri+"}")),None)
        if name in known:continue
        if name in values and v in values[name]:continue
        if k==LOEXT+"paragraph-composer" and v=="false":continue
        unsupported("unsupported visible property: "+str(name or k)+"="+v)
def roots(data):
    content=parse_xml(data["content.xml"]);styles=parse_xml(data["styles.xml"])
    require(content.tag==q("office:document-content") and styles.tag==q("office:document-styles"),"wrong document root")
    for root in (content,styles):
        if get(root,"office:version") not in ("1.2","1.3","1.4"):unsupported("unsupported ODF version")
        only_attrs(root,("office:version",))
        whitespace(root)
        for n in root:
            if n.tag==q("office:scripts"):
                require(not len(n) and not (n.text or "").strip(),"scripts forbidden")
            elif n.tag not in {q(x) for x in ("office:font-face-decls","office:styles","office:automatic-styles","office:master-styles","office:body")}:
                unsupported("unknown document structure: "+n.tag)
            if sum(c.tag==n.tag for c in root)>1:raise DocumentError("duplicate document section")
    return content,styles
def family_name(value):
    return value.strip().strip("'").strip('"')
class Styles:
    def __init__(self,content,styles):
        self.fonts={};self.named={};self.defaults={};self.pages={};self.masters={}
        for root in (styles,content):
            f=root.find(q("office:font-face-decls"))
            if f is not None:
                for e in f:
                    if e.tag!=q("style:font-face"):unsupported("unsupported font declaration")
                    n=get(e,"style:name");v=get(e,"svg:font-family")
                    require(n and v and not len(e),"invalid font face")
                    # An identically named declaration may appear in both parts.
                    if n in self.fonts:require(self.fonts[n]==family_name(v),"ambiguous font face")
                    self.fonts[n]=family_name(v)
            for section in ("office:styles","office:automatic-styles","office:master-styles"):
                box=root.find(q(section))
                if box is None:continue
                for e in box:
                    n=get(e,"style:name");f=get(e,"style:family")
                    if e.tag==q("style:style"):
                        require(n and f and (f,n) not in self.named,"duplicate/missing style");self.named[f,n]=e
                    elif e.tag==q("style:default-style"):
                        require(f and f not in self.defaults,"duplicate/missing default style");self.defaults[f]=e
                    elif e.tag==q("style:page-layout"):
                        require(n and n not in self.pages,"duplicate page layout");self.pages[n]=e
                    elif e.tag==q("style:master-page"):
                        require(n and n not in self.masters,"duplicate master");self.masters[n]=e
                    elif e.tag in {q("text:outline-style"),q("text:notes-configuration"),q("text:linenumbering-configuration"),LOEXT+"theme"}:
                        # These generated definitions are inert without a
                        # corresponding body field. Explicit line numbering
                        # is visible and cannot be dropped.
                        if e.tag==q("text:linenumbering-configuration") and get(e,"text:number-lines","false")!="false":
                            unsupported("line numbering")
                    else:unsupported("unsupported common style object: "+e.tag)
    def chain(self,f,n,stack=()):
        if not n:return []
        key=(f,n)
        if key in stack or len(stack)>=20:raise DocumentError("style inheritance cycle")
        if key not in self.named:unsupported("unresolved style: "+str(key))
        e=self.named[key]
        only_attrs(e,("style:name","style:family","style:parent-style-name","style:class","style:display-name","style:next-style-name","style:master-page-name"))
        return self.chain(f,get(e,"style:parent-style-name"),(*stack,key))+[e]
    def check_text(self,e,s):
        known=("style:font-name","fo:font-family","fo:font-size","fo:font-weight","fo:font-style","style:text-underline-style")
        # Language metadata and alternate-script defaults are not used
        # by this Latin-script model. Explicit visible effects are denied.
        meta=("fo:language","fo:country","style:font-name-asian","style:font-size-asian",
              "style:language-asian","style:country-asian","style:font-name-complex","style:font-size-complex",
              "style:language-complex","style:country-complex")
        neutral_props(e,(*known,*meta),{"fo:color":{"#000000"},"style:text-underline-width":{"auto"},
            "style:text-underline-color":{"font-color"},"style:text-underline-type":{"single"}})
        if len(e):unsupported("unsupported text property child")
        font=get(e,"style:font-name");family=get(e,"fo:font-family")
        found=self.fonts.get(font,font) if font else None
        if family and found and family_name(family)!=found:unsupported("conflicting font family")
        chosen=found or (family_name(family) if family else s.font)
        size=parse_size(get(e,"fo:font-size")) if get(e,"fo:font-size") else s.half_points
        bold=get(e,"fo:font-weight","bold" if s.bold else "normal")
        italic=get(e,"fo:font-style","italic" if s.italic else "normal")
        under=get(e,"style:text-underline-style","solid" if s.underline else "none")
        if bold not in ("normal","bold") or italic not in ("normal","italic") or under not in ("none","solid"):unsupported("unsupported font effect")
        return Style(chosen,size,bold=="bold",italic=="italic",under=="solid")
    def check_para(self,e,alignment,tabs):
        neutral_props(e,("fo:text-align",),{"style:justify-single-word":{"false"},"style:text-autospace":{"ideograph-alpha"},
            "style:punctuation-wrap":{"hanging"},"style:line-break":{"strict"},"style:writing-mode":{"page","lr-tb"},
            "style:page-number":{"auto"},"style:font-independent-line-spacing":{"false"}})
        al=get(e,"fo:text-align",alignment);al={"start":"left","end":"right"}.get(al,al)
        if al not in ALIGN:unsupported("paragraph alignment "+str(al))
        children=list(e)
        if children:
            if len(children)!=1 or children[0].tag!=q("style:tab-stops"):unsupported("unsupported paragraph property child")
            ts=children[0];only_attrs(ts,());whitespace(ts);out=[]
            for tab in ts:
                if tab.tag!=q("style:tab-stop") or len(tab):unsupported("tab stop structure")
                only_attrs(tab,("style:position","style:type"))
                if get(tab,"style:type","left")!="left":unsupported("non-left tab")
                out.append(parse_length(get(tab,"style:position")))
            tabs=tuple(out)
        return al,tabs
    def paragraph(self,n):
        s=Style();al="left";tabs=();master=None
        chain=([self.defaults["paragraph"]] if "paragraph" in self.defaults else [])+self.chain("paragraph",n)
        for e in chain:
            if get(e,"style:master-page-name"):unsupported("explicit master-page change/page break")
            seen=set()
            for c in e:
                if c.tag in seen:raise DocumentError("duplicate paragraph style properties")
                seen.add(c.tag)
                if c.tag==q("style:paragraph-properties"):al,tabs=self.check_para(c,al,tabs)
                elif c.tag==q("style:text-properties"):s=self.check_text(c,s)
                else:unsupported("unsupported paragraph style child: "+c.tag)
        return s,al,tabs,master
    def character(self,n,s):
        for e in self.chain("text",n):
            if len(e)!=1 or e[0].tag!=q("style:text-properties"):unsupported("unsupported character style structure")
            s=self.check_text(e[0],s)
        return s
    def page_margins(self,master):
        if len(self.masters)!=1 or len(self.pages)!=1:unsupported("multiple or absent master/page layouts")
        e=next(iter(self.masters.values()))
        if master and master!=get(e,"style:name"):unsupported("changed master page")
        only_attrs(e,("style:name","style:page-layout-name","draw:style-name"))
        if len(e):unsupported("header/footer/master page content")
        n=get(e,"style:page-layout-name")
        if n not in self.pages:unsupported("unknown page layout")
        if get(e,"draw:style-name"):
            for z in self.chain("drawing-page",get(e,"draw:style-name")):
                if len(z)!=1 or z[0].tag!=q("style:drawing-page-properties"):unsupported("drawing-page style")
                neutral_props(z[0],(),{"draw:background-size":{"full"}})
        e=self.pages[n];only_attrs(e,("style:name",))
        pp=e.find(q("style:page-layout-properties"))
        if pp is None or sum(c.tag==pp.tag for c in e)!=1:unsupported("page layout properties")
        for c in e:
            if c is pp:continue
            if c.tag not in (q("style:header-style"),q("style:footer-style")) or len(c) or c.attrib:unsupported("unsupported page layout child")
        known=("fo:page-width","fo:page-height","fo:margin-left","fo:margin-right","fo:margin-top","fo:margin-bottom")
        # LibreOffice writes a disabled grid and an unused default
        # footnote separator even when the document has neither.
        for k,v in pp.attrib.items():
            if k in {q(n) for n in known}:continue
            if k==LOEXT+"margin-gutter" and parse_length(v)==0:continue
            if k==q("style:layout-grid-mode") and v=="none":continue
            if k in {q("style:"+n) for n in ("layout-grid-color","layout-grid-lines","layout-grid-base-height","layout-grid-ruby-height","layout-grid-ruby-below")} and get(pp,"style:layout-grid-mode")=="none":continue
            if k in (q("style:layout-grid-print"),q("style:layout-grid-display")) and v=="false":continue
            if k==q("style:footnote-max-height") and parse_length(v)==0:continue
            if k==q("style:num-format") and v=="1":continue
            if k==q("style:print-orientation") and v=="portrait":continue
            if k==q("style:writing-mode") and v=="lr-tb":continue
            unsupported("unsupported page property "+k)
        if abs(parse_length(get(pp,"fo:page-width"))-21000)>2 or abs(parse_length(get(pp,"fo:page-height"))-29700)>2:unsupported("only A4 portrait")
        for c in pp:
            if c.tag!=q("style:footnote-sep") or len(c):unsupported("unsupported layout content")
        return tuple(parse_length(get(pp,"fo:margin-"+side)) for side in ("left","right","top","bottom"))
    def graphic(self,n):
        # Only as-character embedded images. Generated named graphics
        # styles may contain inactive paragraph anchoring defaults.
        defaults=self.defaults.get("graphic")
        if defaults is not None:
            require(len({x.tag for x in defaults})==len(defaults),"duplicate default graphic properties")
            pg=defaults.find(q("style:graphic-properties"))
            if pg is not None:
                neutral_props(pg,(),{"svg:stroke-color":{"#3465a4"},"draw:fill-color":{"#729fcf"},
                  "fo:wrap-option":{"no-wrap"},"draw:shadow-offset-x":{"0.1181in"},"draw:shadow-offset-y":{"0.1181in"},
                  "draw:start-line-spacing-horizontal":{"0.1114in"},"draw:start-line-spacing-vertical":{"0.1114in"},
                  "draw:end-line-spacing-horizontal":{"0.1114in"},"draw:end-line-spacing-vertical":{"0.1114in"},
                  "style:flow-with-text":{"false"}})
        for e in self.chain("graphic",n):
            if len(e)!=1 or e[0].tag!=q("style:graphic-properties"):unsupported("graphic style structure")
            neutral_props(e[0],(),{"text:anchor-type":{"paragraph","as-char"},"svg:x":{"0in","0cm"},"svg:y":{"0in","0cm"},
                "style:wrap":{"dynamic","none","parallel"},"style:number-wrapped-paragraphs":{"no-limit"},"style:wrap-contour":{"false"},
                "style:vertical-pos":{"top"},"style:vertical-rel":{"baseline","paragraph"},"style:horizontal-pos":{"center"},
                "style:horizontal-rel":{"paragraph"},"draw:fill":{"none"},"style:mirror":{"none"},
                "fo:clip":{"rect(0in, 0in, 0in, 0in)","rect(0cm, 0cm, 0cm, 0cm)","rect(0in 0in 0in 0in)"},
                "draw:luminance":{"0%"},"draw:contrast":{"0%"},"draw:red":{"0%"},"draw:green":{"0%"},"draw:blue":{"0%"},
                "draw:gamma":{"100%"},"draw:color-inversion":{"false"},"draw:image-opacity":{"100%"},"draw:color-mode":{"standard"}})
# Frozen AWD1/WRT2 Latin/accent/symbol subset. C reader uses the
# same explicit code point ranges rather than locale categories.
TEXT_RANGES=((9,10),(32,126),(160,172),(174,591),(768,879),(8192,8202),
             (8208,8233),(8239,8287),(8352,8384),(8592,8703),(9632,9727))
def latin_text(text):
    if any(not any(lo<=ord(ch)<=hi for lo,hi in TEXT_RANGES) for ch in text):
        unsupported("text requires unsupported script/font coverage")
    return text
def import_odt(raw):
    data=archive(raw);man=manifest_check(data);content,styles=roots(data);st=Styles(content,styles)
    body=content.find(q("office:body"));require(body is not None and len(body)==1 and body[0].tag==q("office:text"),"not an ODF text document")
    office=body[0];only_attrs(office,("text:use-soft-page-breaks",))
    whitespace(office)
    paragraphs=[];used_images=set();master=None;text_bytes=inline_count=picture_count=0
    def pic(e):
        nonlocal picture_count,inline_count
        picture_count+=1;inline_count+=1
        require(picture_count<=16 and inline_count<=2048,"import inline/image count limit")
        only_attrs(e,("draw:name","draw:style-name","text:anchor-type","svg:width","svg:height","draw:z-index"))
        if get(e,"text:anchor-type")!="as-char":unsupported("only inline image anchoring")
        if get(e,"draw:style-name"):st.graphic(get(e,"draw:style-name"))
        whitespace(e);children=list(e)
        if len(children) not in (1,2) or children[0].tag!=q("draw:image") or (len(children)==2 and children[1].tag!=q("svg:desc")):unsupported("unsupported frame content")
        im=children[0];only_attrs(im,("xlink:href","xlink:type","xlink:show","xlink:actuate","draw:mime-type"))
        if len(im) or (im.text or "").strip():unsupported("non-file image")
        path=get(im,"xlink:href")
        if not path or not path.startswith("Pictures/") or path not in data:unsupported("image not an embedded package member")
        if get(im,"xlink:type","simple")!="simple" or get(im,"xlink:show","embed")!="embed" or get(im,"xlink:actuate","onLoad")!="onLoad":unsupported("external image reference")
        mime=man.get(path)
        if get(im,"draw:mime-type") and get(im,"draw:mime-type")!=mime:raise DocumentError("image MIME mismatch")
        fmt=image_info(data[path]);expect={"JPEG":"image/jpeg","PNG":"image/png","BMP":"image/bmp"}[fmt]
        require(mime==expect or (fmt=="BMP" and mime=="image/x-ms-bmp"),"declared raster MIME mismatch")
        desc=""
        if len(children)==2:
            d=children[1];only_attrs(d,());require(not len(d),"image description structure");desc=d.text or ""
        used_images.add(path)
        return picture_from_bytes(data[path],parse_length(get(e,"svg:width")),parse_length(get(e,"svg:height")),desc)
    def inline(e,style,items):
        def append(s,t,plain=False):
            nonlocal text_bytes,inline_count
            if not t:return
            if plain and ("\n" in t or "\t" in t or "\r" in t or "  " in t):
                unsupported("ambiguous ordinary ODF whitespace; use text:s/tab/line-break")
            checked_style(s);latin_text(t);text_bytes+=len(utf(t,MAX_TEXT));require(text_bytes<=MAX_TEXT,"import total text limit")
            if items and isinstance(items[-1],Text) and items[-1].style==s:items[-1]=Text(s,items[-1].text+t)
            else:
                inline_count+=1;require(inline_count<=2048,"import inline count limit");items.append(Text(s,t))
        append(style,e.text,True)
        for c in e:
            if c.tag==q("text:span"):
                only_attrs(c,("text:style-name",));inline(c,st.character(get(c,"text:style-name"),style),items)
            elif c.tag==q("text:s"):
                only_attrs(c,("text:c",));require(not len(c) and not c.text,"invalid space element")
                count=get(c,"text:c","1");require(re.fullmatch(r"[1-9][0-9]{0,4}",count) and int(count)<=MAX_TEXT,"space count")
                require(text_bytes+int(count)<=MAX_TEXT,"import total expanded space limit");append(style," "*int(count))
            elif c.tag in (q("text:line-break"),q("text:tab")):
                only_attrs(c,());require(not len(c) and not c.text,"invalid tab/newline element")
                append(style,"\n" if c.tag==q("text:line-break") else "\t")
            elif c.tag==q("draw:frame"):items.append(pic(c))
            else:unsupported("unsupported inline object: "+c.tag)
            append(style,c.tail,True)
    for p in office:
        if p.tag==q("text:sequence-decls"):
            for x in p:
                if x.tag!=q("text:sequence-decl") or len(x) or (x.text or "").strip():unsupported("unsupported sequence declaration")
            continue
        if p.tag!=q("text:p"):unsupported("unsupported body object: "+p.tag)
        only_attrs(p,("text:style-name",))
        s,al,tabs,m=st.paragraph(get(p,"text:style-name"))
        if m:
            if master and master!=m:unsupported("multiple masters used")
            master=m
        items=[];inline(p,s,items)
        if not items and s!=Style():unsupported("nonstandard empty paragraph formatting")
        paragraphs.append(Paragraph(al,tabs,tuple(items)));require(len(paragraphs)<=256,"import paragraph count limit")
    if not paragraphs:unsupported("no paragraph content")
    all_images={name for name in data if name.startswith("Pictures/") and not name.endswith("/")}
    if used_images!=all_images:unsupported("unreferenced embedded image")
    d=canonical(Document(st.page_margins(master),tuple(paragraphs)));encode_awd(d);return d

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("direction",choices=("import-odt","export-odt"))
    p.add_argument("source",type=Path);p.add_argument("destination",type=Path);a=p.parse_args()
    with a.source.open("rb") as f:raw=f.read(MAX_ZIP+1)
    result=encode_awd(import_odt(raw)) if a.direction=="import-odt" else export_odt(decode_awd(raw))
    with a.destination.open("xb") as f:f.write(result)
if __name__=="__main__":main()
