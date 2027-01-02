"""Bounded offline AtlasDB 0.1 model and typed CSV exchange.

No live memory, device, SQL parser, file write or privilege.
"""
from dataclasses import dataclass
import csv
import hashlib
import io
import re
import struct

IMAGE_SHA="8852b2bdf64fcb21de8471b0c6bc0322bf2163ecef7b79ed7decabe6ee3d92eb"
POOL=tuple(b"AtlasDB VAL FK JOINChildParentIN USEEMPTYNO PARENTRANGETableEDIT")
QUERY_SHA="160a86658e44b5ea1a449d5d78ee8baca30d8190fba9fd14f5f080b7e7761b16"
QUERY_POOL=tuple(b"AtlasDB V FK JOINChildParentIN USEEMPTYNO PARENTRANGENO MATCHTableEDIT")
PROFILES={IMAGE_SHA:POOL,QUERY_SHA:QUERY_POOL}
HEADER=b"ADB1\x01\x00\x03\x03"
RECORD=struct.Struct("<HhH")
MAX_CSV=512

class DBError(ValueError):
    pass

def require(yes,why):
    if not yes:
        raise DBError(why)

@dataclass(frozen=True)
class Child:
    parent:int
    value:int

@dataclass(frozen=True)
class Database:
    parents:tuple
    children:tuple

def valid_value(v):
    return type(v) is int and -999<=v<=999

def check(db):
    require(type(db) is Database and type(db.parents) is tuple and len(db.parents)==3
            and type(db.children) is tuple and len(db.children)==3,"DB table dimensions")
    require(all(v is None or valid_value(v) for v in db.parents),"parent value range")
    for c in db.children:
        if c is not None:
            require(type(c) is Child and type(c.parent) is int and 1<=c.parent<=3
                    and valid_value(c.value),"invalid child record")
            require(db.parents[c.parent-1] is not None,"dangling foreign key")

def signed(v):
    return v if v<32768 else v-65536

def snapshot(image,words):
    """Format-check a previously captured coherent committed state.

    Exact image hash does not prove capture provenance. Caller must
    supply the committed state, never read a changing bank directly.
    """
    require(type(image) is bytes,"unrecognized AtlasDB executable")
    pool=PROFILES.get(hashlib.sha256(image).hexdigest())
    require(pool is not None,"unrecognized AtlasDB executable")
    require(type(words) is tuple and len(words)==79+len(pool) and
            all(type(w) is int and 0<=w<=65535 for w in words),"invalid DB snapshot")
    m=words[64:]
    require(m[15:]==pool,"DB literal pool mismatch")
    parents=[];children=[]
    for v,w,f in zip(m[6:9],m[9:12],m[12:15]):
        require(0<=v<=1999,"parent state range")
        parents.append(None if v==0 else v-1000)
        if f:
            children.append(Child(f,signed(w)))
        else:
            require(w==0,"noncanonical absent child value")
            children.append(None)
    db=Database(tuple(parents),tuple(children))
    check(db)
    return db

def encode_db(db):
    check(db)
    out=bytearray(HEADER)
    for p,c in zip(db.parents,db.children):
        out.extend(RECORD.pack(0 if p is None else p+1000,0 if c is None else c.value,
                               0 if c is None else c.parent))
    return bytes(out)

def decode_db(raw):
    require(type(raw) is bytes and len(raw)==len(HEADER)+3*RECORD.size and raw.startswith(HEADER),
            "DB header or length")
    p=[];c=[]
    for v,w,f in RECORD.iter_unpack(raw[len(HEADER):]):
        require(v<=1999,"parent range")
        require(f or w==0,"noncanonical absent child")
        p.append(None if v==0 else v-1000)
        c.append(Child(f,w) if f else None)
    db=Database(tuple(p),tuple(c));check(db);return db

def join(db,*,parent=None,minimum=None,maximum=None):
    check(db)
    require(parent is None or type(parent) is int and 1<=parent<=3,"invalid parent filter")
    require(all(v is None or valid_value(v) for v in (minimum,maximum)),"invalid value filter")
    require(minimum is None or maximum is None or minimum<=maximum,"inverted value filter")
    return tuple((i,c.value,c.parent,db.parents[c.parent-1]) for i,c in enumerate(db.children,1)
                 if c is not None and (parent is None or parent==c.parent)
                 and (minimum is None or minimum<=c.value)
                 and (maximum is None or c.value<=maximum))

def _csv(header,rows):
    return (",".join(header)+"\r\n"+"".join(",".join(map(str,row))+"\r\n" for row in rows)).encode("ascii")

def export_csv(db):
    check(db)
    return (_csv(("id","value"),((i,v) for i,v in enumerate(db.parents,1) if v is not None)),
            _csv(("id","parent_id","value"),((i,c.parent,c.value) for i,c in enumerate(db.children,1) if c is not None)))

def _num(s):
    require(re.fullmatch(r"(?:0|-?[1-9][0-9]{0,2})",s) is not None,"canonical integer required")
    return int(s)

def _parse(raw,header):
    require(type(raw) is bytes and 0<len(raw)<=MAX_CSV,"CSV size")
    try:
        text=raw.decode("utf-8-sig")
        require(text.isascii() and all(ord(ch)>=32 or ch in "\r\n" for ch in text)
                and "\r" not in text.replace("\r\n",""),"CSV character or newline")
        rows=list(csv.reader(io.StringIO(text,newline=""),strict=True))
    except (UnicodeError,csv.Error,ValueError) as exc:
        if isinstance(exc,DBError):raise
        raise DBError("invalid CSV") from exc
    require(rows and rows[0]==list(header) and len(rows)<=4,"CSV header or row count")
    result={}
    for row in rows[1:]:
        require(len(row)==len(header),"CSV column count")
        nums=tuple(_num(s) for s in row)
        require(1<=nums[0]<=3 and nums[0] not in result,"invalid or duplicate primary key")
        result[nums[0]]=nums[1:]
    return result

def import_csv(parent_csv,child_csv):
    p=_parse(parent_csv,("id","value"))
    c=_parse(child_csv,("id","parent_id","value"))
    db=Database(tuple(p[i][0] if i in p else None for i in range(1,4)),
                tuple(Child(*c[i]) if i in c else None for i in range(1,4)))
    check(db)
    return db
