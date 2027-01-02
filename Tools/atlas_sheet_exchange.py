"""Bounded offline Atlas Sheet 0.1 model, not a live capture or guest service."""
from dataclasses import dataclass
import hashlib
import io
import struct
import xml.etree.ElementTree as ET
import zipfile
import zlib

IMAGE_SHA256 = "727d9f6da1305473e019a7c489de985de8e6f0634f204806c4d55641a87283b6"
POOL = tuple(b"Sheet N/P E = QCellERROR")
MIME = b"application/vnd.oasis.opendocument.spreadsheet"
NS = {
    "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
    "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
    "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
    "manifest": "urn:oasis:names:tc:opendocument:xmlns:manifest:1.0",
}
OF = "urn:oasis:names:tc:opendocument:xmlns:of:1.2"
HEADER = b"ASH1\x01\x00\x09\x00"
RECORD = struct.Struct("<BBhBB")

class SheetError(ValueError):
    pass

def require(v, why):
    if not v:
        raise SheetError(why)

@dataclass(frozen=True)
class Cell:
    kind: int = 0
    literal: int = 0
    left: int = 0
    right: int = 0

@dataclass(frozen=True)
class Sheet:
    cells: tuple
    @property
    def values(self):
        return calculate(self)

def check(model):
    require(type(model) is Sheet and type(model.cells) is tuple and len(model.cells)==9,
            "worksheet must contain exactly nine cells")
    for c in model.cells:
        require(type(c) is Cell and all(type(v) is int for v in
            (c.kind,c.literal,c.left,c.right)), "invalid cell")
        if c.kind==0:
            require(-999<=c.literal<=999 and c.left==c.right==0,"invalid literal")
        else:
            require(c.kind in (1,2) and c.literal==0 and
                    0<=c.left<9 and 0<=c.right<9,"invalid formula")

def calculate(model):
    """Independent depth-first graph evaluation, not the guest's nine-pass algorithm."""
    check(model)
    done={}
    def visit(i, active):
        if i in done:
            return done[i]
        if i in active:
            return None
        c=model.cells[i]
        if c.kind==0:
            value=c.literal
        else:
            a=visit(c.left,active|{i})
            b=visit(c.right,active|{i})
            value=None if a is None or b is None else (a+b if c.kind==1 else a-b)
            if value is not None and not -9999<=value<=9999:
                value=None
        done[i]=value
        return value
    return tuple(visit(i,set()) for i in range(9))

def signed(v):
    return v if v<32768 else v-65536

def snapshot(image, words):
    """Decode only a previously captured, coherent committed state, never live RAM.

    Image binding is a format/layout check, not evidence of snapshot provenance.
    The caller owns the provenance and transaction boundary.
    """
    require(type(image) is bytes and hashlib.sha256(image).hexdigest()==IMAGE_SHA256,
            "unrecognized worksheet executable")
    require(type(words) is tuple and len(words)==130 and
            all(type(w) is int and 0<=w<=65535 for w in words),"invalid snapshot size or word")
    m=words[64:]
    require(m[42:]==POOL,"literal pool mismatch")
    cells=[]
    for i in range(9):
        flag=signed(m[15+i])
        require(flag in (-2,-1,0,1,2),"invalid formula state")
        if flag==0:
            cells.append(Cell(literal=signed(m[6+i])))
        else:
            cells.append(Cell(abs(flag),0,m[24+i],m[33+i]))
    model=Sheet(tuple(cells))
    for i,value in enumerate(model.values):
        flag=signed(m[15+i])
        if flag!=0:
            require((flag>0)==(value is None),"formula pending status mismatch")
        if value is not None:
            require(signed(m[6+i])==value,"cell cache mismatch")
    return model

def encode_sheet(model):
    check(model)
    return HEADER+b"".join(RECORD.pack(c.kind,0,c.literal,c.left,c.right) for c in model.cells)

def decode_sheet(data):
    require(type(data) is bytes and len(data)==len(HEADER)+9*RECORD.size and data.startswith(HEADER),
            "invalid worksheet header or length")
    cells=[]
    for kind,reserved,literal,left,right in RECORD.iter_unpack(data[len(HEADER):]):
        require(reserved==0,"noncanonical reserved field")
        cells.append(Cell(kind,literal,left,right))
    model=Sheet(tuple(cells))
    check(model)
    return model

def q(name):
    prefix,key=name.split(":")
    return "{"+NS[prefix]+"}"+key

def node(name, attrs=None, parent=None):
    result=ET.Element(q(name), {q(k):v for k,v in (attrs or {}).items()})
    if parent is not None:
        parent.append(result)
    return result

def xml(root):
    for p,u in NS.items():
        ET.register_namespace(p,u)
    return ET.tostring(root,encoding="utf-8",xml_declaration=True)

def ref(i):
    return chr(65+i%3)+str(i//3+1)

def export_ods(model):
    values=model.values
    require(all(v is not None for v in values),
            "unresolved formula: repair the worksheet before ODS export")
    root=node("office:document-content",{"office:version":"1.2"})
    root.set("xmlns:of",OF)
    body=node("office:body",parent=root)
    spread=node("office:spreadsheet",parent=body)
    table=node("table:table",{"table:name":"Atlas Sheet"},spread)
    node("table:table-column",{"table:number-columns-repeated":"3"},table)
    for i in range(9):
        if i%3==0:
            row=node("table:table-row",parent=table)
        c=model.cells[i]
        a={"office:value-type":"float","office:value":str(values[i])}
        if c.kind:
            op="+" if c.kind==1 else "-"
            a["table:formula"]=f"of:=[.{ref(c.left)}]{op}[.{ref(c.right)}]"
        cell=node("table:table-cell",a,row)
        node("text:p",parent=cell).text=str(values[i])
    manifest=node("manifest:manifest",{"manifest:version":"1.2"})
    node("manifest:file-entry",{"manifest:full-path":"/","manifest:version":"1.2",
         "manifest:media-type":MIME.decode("ascii")},manifest)
    node("manifest:file-entry",{"manifest:full-path":"content.xml",
         "manifest:media-type":"text/xml"},manifest)
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w") as archive:
        for name,data in (("mimetype",MIME),("content.xml",xml(root)),
                          ("META-INF/manifest.xml",xml(manifest))):
            info=zipfile.ZipInfo(name,(1980,1,1,0,0,0))
            info.compress_type=zipfile.ZIP_STORED
            archive.writestr(info,data)
    return out.getvalue()

# Only the explicitly representable ODS subset, never a general office parser.
MAX_ODS = 65536

def _package(raw):
    require(type(raw) is bytes and 0<len(raw)<=MAX_ODS and raw.startswith(b"PK\x03\x04"),
            "ODS size or header")
    require(len(raw)>=22,"ODS end record")
    sig,disk,cd_disk,n_disk,n_all,cd_size,cd_offset,comment=struct.unpack_from("<4s4H2IH",raw,len(raw)-22)
    require(sig==b"PK\x05\x06" and disk==cd_disk==comment==0 and n_disk==n_all==3
            and cd_offset+cd_size==len(raw)-22,"unsupported ODS end record")
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            entries=z.infolist()
            require(len(entries)==3 and entries[0].filename=="mimetype"
                    and {i.filename for i in entries}=={"mimetype","content.xml","META-INF/manifest.xml"}
                    and not z.comment and entries[0].header_offset==0,
                    "unsupported ODS package members")
            require(entries[0].compress_type==zipfile.ZIP_STORED and not entries[0].extra,
                    "ODS mimetype must be first and stored")
            require(sum(i.file_size for i in entries)<=MAX_ODS,
                    "ODS expanded size")
            for i in entries:
                mode=(i.external_attr>>16)&0o170000
                require(0<i.file_size<=MAX_ODS and not i.is_dir() and mode in (0,0o100000)
                        and i.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED)
                        and not i.flag_bits & ~0x808,
                        "unsupported ODS ZIP member")
            result={i.filename:z.read(i) for i in entries}
    except (zipfile.BadZipFile,OSError,RuntimeError,NotImplementedError,EOFError,ValueError,zlib.error) as exc:
        if isinstance(exc,SheetError):
            raise
        raise SheetError("invalid ODS archive") from exc
    require(result["mimetype"]==MIME,"not an ODF spreadsheet")
    return result

def _parse(data):
    try:
        text=data.decode("utf-8")
        require("<!" not in text and text.count("<?")<=1 and
                ("<?" not in text or text.startswith("<?xml ")),
                "unsafe or unsupported XML construct")
        declared={};pending={};stack=[];scopes={}
        doc=ET.iterparse(io.StringIO(text),events=("start","end","start-ns"))
        count=0
        for kind,value in doc:
            if kind=="start-ns":
                prefix,uri=value
                require(prefix not in declared or declared[prefix]==uri,
                        "rebound XML namespace")
                declared[prefix]=uri;pending[prefix]=uri
            elif kind=="start":
                count+=1
                require(count<=64 and len(stack)<16 and len(declared)<=16,"ODS XML structure bound")
                scope=dict(stack[-1]) if stack else {}
                scope.update(pending);pending.clear()
                stack.append(scope);scopes[value]=scope
            else:
                stack.pop()
        root=doc.root
        require(root is not None,"ODS XML root")
        return root,scopes
    except (UnicodeError,ET.ParseError,ValueError) as exc:
        if isinstance(exc,SheetError):
            raise
        raise SheetError("invalid ODS XML") from exc

def _shape(e,name,attributes,children=None,*,allow_text=False):
    require(e.tag==q(name) and e.attrib=={q(k):v for k,v in attributes.items()},
            "unsupported ODS element or properties: "+name)
    require(not e.tail or not e.tail.strip(),"unsupported mixed XML content")
    if not allow_text:
        require(not e.text or not e.text.strip(),"unsupported XML text")
    if children is not None:
        require(len(e)==children,"unsupported child count: "+name)
    return e

def _number(text):
    import re
    require(type(text) is str and re.fullmatch(r"(?:0|-?[1-9][0-9]{0,3})",text),
            "only canonical signed integer cells")
    return int(text)

def import_ods(raw):
    """Import the narrowly documented 3x3 core package, no arbitrary ODS."""
    import re
    p=_package(raw)
    manifest,_=_parse(p["META-INF/manifest.xml"])
    _shape(manifest,"manifest:manifest",{"manifest:version":"1.2"},2)
    _shape(manifest[0],"manifest:file-entry",{"manifest:full-path":"/",
        "manifest:version":"1.2","manifest:media-type":MIME.decode("ascii")},0)
    _shape(manifest[1],"manifest:file-entry",{"manifest:full-path":"content.xml",
        "manifest:media-type":"text/xml"},0)
    root,ns=_parse(p["content.xml"])
    _shape(root,"office:document-content",{"office:version":"1.2"},1)
    body=_shape(root[0],"office:body",{},1)
    sheet=_shape(body[0],"office:spreadsheet",{},1)
    table=_shape(sheet[0],"table:table",{"table:name":"Atlas Sheet"},4)
    _shape(table[0],"table:table-column",{"table:number-columns-repeated":"3"},0)
    cells=[];cached=[]
    for row in list(table)[1:]:
        _shape(row,"table:table-row",{},3)
        for e in row:
            require(e.tag==q("table:table-cell"),"only ordinary ODS cells")
            val=e.get(q("office:value"))
            value=_number(val)
            attributes={"office:value-type":"float","office:value":val}
            formula=e.get(q("table:formula"))
            if formula is None:
                c=Cell(literal=value)
            else:
                attributes["table:formula"]=formula
                m=re.fullmatch(r"([A-Za-z_][A-Za-z0-9_.-]*):=\[\.([A-C][1-3])\]([+-])\[\.([A-C][1-3])\]",formula)
                require(m is not None and ns[e].get(m.group(1))==OF,
                        "only same-sheet addition/subtraction supported")
                def idx(s):return (int(s[1])-1)*3+ord(s[0])-65
                c=Cell(1 if m.group(3)=="+" else 2,0,idx(m.group(2)),idx(m.group(4)))
            _shape(e,"table:table-cell",attributes,1)
            shown=_shape(e[0],"text:p",{},0,allow_text=True)
            require(shown.text==val,"ODS cell display/cache mismatch")
            cells.append(c);cached.append(value)
    model=Sheet(tuple(cells))
    require(model.values==tuple(cached),"ODS formula result or Atlas range mismatch")
    return model

def stage_keys(model):
    """Bounded edit sequence exclusively for a newly started, blank Sheet."""
    check(model)
    keys=[];position=0
    for i,c in enumerate(model.cells):
        if c.kind==0 and c.literal==0:
            continue
        keys.extend("N"*(i-position));position=i
        if c.kind:
            op="+" if c.kind==1 else "-"
            keys.extend("="+chr(65+c.left)+op+chr(65+c.right)+"\n")
        else:
            keys.extend("E"+str(c.literal)+"\n")
    keys.extend("P"*position)
    require(len(keys)<=70,"worksheet restore event budget")
    return tuple(map(ord,keys))

def stage_reference(image,model,mode):
    """Fresh private functional guest; no mutation of any running guest.

    The result is eligible for *reference* use only after complete
    validation; callers must not replay these ordinary edits into a
    live worksheet as a transactional import mechanism.
    """
    from atlas_app import AppMachine,AppError,TEXT,GUI
    require(type(image) is bytes and hashlib.sha256(image).hexdigest()==IMAGE_SHA256,
            "unrecognized worksheet executable")
    require(type(mode) is int and mode in (TEXT,GUI),"invalid worksheet mode")
    keys=stage_keys(model)
    try:
        fresh=AppMachine(image,TEXT)
        for k in keys:
            fresh.key(k)
        if mode==GUI:
            fresh.switch(GUI)
    except AppError as e:
        raise SheetError("worksheet restore event failed") from e
    require(snapshot(image,fresh._locals+fresh.memory)==model,
            "worksheet restore verification failed")
    require(fresh.frame.mode==mode and fresh._locals[0]==0,
            "worksheet restore mode/selection mismatch")
    return fresh
