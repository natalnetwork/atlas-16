"""Bounded offline Atlas Sheet 0.1 model, not a live capture or guest service."""
from dataclasses import dataclass
import hashlib
import io
import struct
import xml.etree.ElementTree as ET
import zipfile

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
