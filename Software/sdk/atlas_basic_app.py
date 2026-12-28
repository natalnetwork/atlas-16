#!/usr/bin/env python3
"""Atlas BASIC App 0.3 host crosscompiler: source -> existing ATX3 bytecode.

No evaluation of source as host code, host I/O or new guest services.
The separate ATX2 batch compiler is unchanged.
"""
import re
import struct
from atlas_basic import BasicError, _Line
from atlas_os_api import AtlasProgram

TEXT,GUI,BOTH=1,2,3
PROFILES={"TEXT":TEXT,"GUI":GUI,"BOTH":BOTH}
EVENTS={"START":0,"KEY":1,"ACTION":2,"MODE":3}
CONSTANTS={**PROFILES,**EVENTS,"TRUE":65535,"FALSE":0}
QUERIES={"EVENTKIND":32,"EVENTVALUE":33,"DISPLAYMODE":34}
KEYWORDS=set(CONSTANTS)|set(QUERIES)|set(
    "APP DIM ON ENDON DRAW ENDDRAW IF THEN ELSE ENDIF WHILE WEND FOR TO NEXT LET REM AND OR XOR NOT LABEL LABELU LABELBUF TEXTVIEW BUTTON STEP EXIT PRINT PRINTU PUTC OSVERSION OSABIVER OSCAPS ABIVERSION CAPABILITIES GFXWIDTH GFXHEIGHT GFXCLEAR FILLRECT PRESENT".split())
TOKEN=re.compile(r'(?P<string>"(?:[^"\r\n]|"")*")|(?P<number>[0-9]+)|(?P<name>[A-Za-z][A-Za-z0-9_]*)|(?P<symbol><=|>=|<>|[<>=()+,\-*])',re.ASCII)
MAX_SCALARS=52
MAX_FOR=4
MAX_MEMORY=2048
MAX_CODE=1018

def tokenize(line):
    tokens=[];at=0
    while at<len(line):
        if line[at] in " \t":at+=1;continue
        m=TOKEN.match(line,at)
        if not m:raise BasicError(f"invalid token at column {at+1}")
        k=m.lastgroup;v=m.group()
        tokens.append((k,v.upper() if k=="name" else v));at=m.end()
        if len(tokens)>4096:raise BasicError("source complexity limit")
    return tokens

def literal(tok):
    if tok[0]!="string":raise BasicError("literal string required")
    text=tok[1][1:-1].replace('""','"')
    if any(not 32<=ord(c)<=126 for c in text) or len(text)>1024:
        raise BasicError("printable ASCII literal limit 1024")
    return text

def valid_name(token):
    k,name=token
    if k!="name" or len(name)>32 or name in KEYWORDS:raise BasicError("invalid or reserved identifier")
    return name

class AppProgram(AtlasProgram):
    def __init__(self):
        super().__init__()
        self.calls=[]
    def _emit(self,op,arg=0):
        if len(self._ins)>=MAX_CODE:raise BasicError("ATX3 instruction limit (1018)")
        super()._emit(op,arg)
    def sys(self,n):self._emit(18,n)
    def dup(self):self._emit(3)
    def drop(self):self._emit(2)
    def mload(self):self._emit(19)
    def mstore(self):self._emit(20)
    def fault_memory(self):
        # Deliberately invalid app-local address, never native RAM or MMIO.
        self.push(65535);self.mload();self.drop()
    def check_range(self,n,*,inclusive=False):
        """Keep top value; fault transaction on a negative or too-large word."""
        self.dup();self.push(0);self.compare("<");nonnegative=self.jump_if_zero()
        self.fault_memory();self.patch(nonnegative)
        self.dup();self.push(n);self.compare("<=" if inclusive else "<")
        fault=self.jump_if_zero();done=self.jump()
        self.patch(fault);self.fault_memory();self.patch(done)
    def mul(self):
        """Two stacked words -> modulo product in at most 16 iterations."""
        x,y,mask,result=56,57,58,59
        self.store(y);self.store(x);self.push(1);self.store(mask)
        self.push(0);self.store(result)
        loop=self.position()
        self.load(mask);done=self.jump_if_zero()
        self.load(y);self.load(mask);self.bit_and();skip=self.jump_if_zero()
        self.load(result);self.load(x);self.add();self.store(result);self.patch(skip)
        for loc in (x,mask):
            self.load(loc);self.dup();self.add();self.store(loc)
        self.jump(loop);self.patch(done);self.load(result)
    def numeric_label(self,signed):
        # x,y remain below value; shared formatter preserves them.
        self.store(60);self.push(int(signed));self.store(59)
        ident=len(self.calls)+1
        self.push(ident);self.store(58);call=self.jump()
        ret=self.position();self.sys(36);self.calls.append((call,ident,ret))
    def emit_formatter(self):
        if not self.calls:return
        target=self.position()
        for call,_,_ in self.calls:self.patch(call,target)
        residue,digit,length,started=60,61,62,63
        def append_digit():
            self.load(length);self.load(digit);self.push(48);self.add();self.mstore()
            self.load(length);self.push(1);self.add();self.store(length)
        self.push(0);self.store(length);self.push(0);self.store(started)
        self.load(59);unsigned=self.jump_if_zero()
        self.load(residue);self.push(0);self.compare("<");positive=self.jump_if_zero()
        self.push(0);self.push(45);self.mstore();self.push(1);self.store(length)
        self.push(0);self.load(residue);self.sub();self.store(residue)
        self.patch(unsigned);self.patch(positive)
        for power in (10000,1000,100,10,1):
            self.push(0);self.store(digit)
            loop=self.position()
            self.load(residue);self.push(0x8000);self.xor()
            self.push(power^0x8000);self.compare(">=");done=self.jump_if_zero()
            self.load(residue);self.push(power);self.sub();self.store(residue)
            self.load(digit);self.push(1);self.add();self.store(digit);self.jump(loop)
            self.patch(done);skip=None
            if power!=1:
                self.load(started);self.load(digit);self.bit_or();skip=self.jump_if_zero()
            append_digit()
            self.push(1);self.store(started)
            if skip is not None:self.patch(skip)
        self.push(0);self.load(length)
        for _,ident,ret in self.calls:
            self.load(58);self.push(ident);self.compare("==");skip=self.jump_if_zero()
            self.jump(ret);self.patch(skip)
        self.fault_memory();self._emit(21)
    def finish(self,flags,te,ge,mem,budget):
        self.emit_formatter()
        if self._unpatched or any(op in (13,14) and arg>=len(self._ins) for op,arg in self._ins):
            raise BasicError("invalid branch fixup")
        if not 1<=len(self._ins)<=MAX_CODE or not 1<=mem<=MAX_MEMORY:raise BasicError("ATX3 capacity")
        return struct.pack("<4s10H",b"ATX3",3,24,len(self._ins),flags,te,ge,mem,budget,0,0)+b"".join(struct.pack("<HH",*i) for i in self._ins)

class Line(_Line):
    def __init__(self,tokens,p,scalars,arrays,strings,section):
        super().__init__(tokens,p,scalars)
        self.arrays=arrays;self.strings=strings;self.section=section
    def expression(self,depth=0):
        self._xor(depth)
        while self.accept("name","OR"):self._xor(depth);self.p.bit_or()
    def _xor(self,depth):
        self._and(depth)
        while self.accept("name","XOR"):self._and(depth);self.p.xor()
    def _and(self,depth):
        self._add(depth)
        while self.accept("name","AND"):self._add(depth);self.p.bit_and()
    def _add(self,depth):
        self._mul(depth)
        while self.peek() in (("symbol","+"),("symbol","-")):
            op=self.take()[1];self._mul(depth);(self.p.add if op=="+" else self.p.sub)()
    def _mul(self,depth):
        self.factor(depth)
        while self.accept("symbol","*"):self.factor(depth);self.p.mul()
    def address(self,name,depth=0):
        if name not in self.arrays:raise BasicError("declared array required")
        base,n=self.arrays[name]
        self.require("symbol","(");self.expression(depth+1);self.require("symbol",")")
        self.p.check_range(n);self.p.push(base);self.p.add()
    def factor(self,depth):
        if depth>48:raise BasicError("expression nesting limit")
        if self.accept("symbol","-"):
            self.p.push(0);self.factor(depth+1);self.p.sub()
        elif self.accept("name","NOT"):
            self.factor(depth+1);self.p.bit_not()
        elif self.accept("symbol","("):
            self.expression(depth+1);self.require("symbol",")")
        else:
            k,v=self.take()
            if k=="number":
                if len(v)>5 or int(v)>65535:raise BasicError("16-bit decimal word required")
                self.p.push(int(v))
            elif k=="name":
                if v in CONSTANTS:self.p.push(CONSTANTS[v])
                elif v in QUERIES:
                    self.require("symbol","(");self.require("symbol",")");self.p.sys(QUERIES[v])
                elif v in self.variables:self.p.load(self.variables[v])
                elif v in self.arrays:self.address(v,depth);self.p.mload()
                else:raise BasicError(f"unknown identifier {v}")
            else:raise BasicError("word expression required")
    def comma(self):self.require("symbol",",")
    def args(self,n):
        for i in range(n):
            if i:self.comma()
            self.expression()
    def string(self,cap):
        s=literal(self.take())
        if len(s)>cap:raise BasicError(f"string exceeds {cap} characters")
        self.p.push(self.strings[s]);self.p.push(len(s))
    def buffer(self,cap):
        k,v=self.take()
        if k!="name" or v not in self.arrays:raise BasicError("declared array required")
        base,n=self.arrays[v];self.p.push(base);self.comma();self.expression()
        self.p.check_range(min(cap,n),inclusive=True)
    def statement(self):
        k,word=self.peek()
        if k=="name" and word in ("LABEL","LABELU","LABELBUF","TEXTVIEW","BUTTON"):
            if self.section not in ("TEXT","GUI"):raise BasicError("UI statements require DRAW block")
            self.take()
            if word=="BUTTON":
                if self.section!="GUI":raise BasicError("BUTTON is GUI only")
                self.args(5);self.comma();self.string(80);self.end();self.p.sys(38)
            elif word=="TEXTVIEW":
                self.args(4);self.comma()
                if self.peek()[0]=="string":self.string(1024)
                else:self.buffer(1024)
                self.comma();self.expression();self.end();self.p.sys(37)
            else:
                self.args(2);self.comma()
                if word=="LABELBUF":
                    self.buffer(80);self.end();self.p.sys(36)
                elif word=="LABEL" and self.peek()[0]=="string":
                    self.string(80);self.end();self.p.sys(36)
                else:
                    self.expression();self.end();self.p.numeric_label(word=="LABEL")
            return
        self.accept("name","LET")
        name=valid_name(self.take())
        if name in self.arrays:
            self.address(name);self.require("symbol","=");self.expression();self.end();self.p.mstore()
        elif name in self.variables:
            self.require("symbol","=");self.expression();self.end();self.p.store(self.variables[name])
        else:raise BasicError("DIM declaration required")

def compile_app(source,*,budget=32767):
    if type(budget) is not int or not 1<=budget<=32767:raise BasicError("budget 1..32767 required")
    if not isinstance(source,str) or len(source)>16384 or any(not(c in "\t\r\n" or 32<=ord(c)<=126) for c in source):
        raise BasicError("source must be ASCII text, at most 16384 bytes")
    rows=[];total=0
    for number,line in enumerate(source.splitlines(),1):
        line=line.strip(" \t")
        if not line or line.startswith("'") or re.match(r'^REM(?:[ \t]|$)',line,re.IGNORECASE):continue
        try:
            tokens=tokenize(line);total+=len(tokens)
            if total>4096:raise BasicError("source complexity limit")
            rows.append((number,tokens))
        except ValueError as exc:raise BasicError(f"line {number}: {exc}") from exc
    if not rows or len(rows[0][1])!=2 or rows[0][1][0]!=("name","APP") or rows[0][1][1][1] not in PROFILES:
        raise BasicError("first statement must be APP TEXT, GUI or BOTH")
    flags=PROFILES[rows[0][1][1][1]]
    p=AppProgram();scalars={};arrays={};strings={};sections={}
    mem=6 # shared numeric formatting scratch, not source-addressable
    i=1
    while i<len(rows) and rows[i][1][0]==("name","DIM"):
        num,tokens=rows[i]
        try:
            parser=Line(tokens,p,scalars,arrays,strings,"DIM")
            parser.require("name","DIM");name=valid_name(parser.take())
            if name in scalars or name in arrays:raise BasicError("duplicate DIM")
            if parser.accept("symbol","("):
                k,v=parser.take()
                if k!="number" or len(v)>4 or not 1<=int(v)<=1024:raise BasicError("array size 1..1024 required")
                n=int(v);parser.require("symbol",")")
                if mem+n>MAX_MEMORY:raise BasicError("array memory capacity")
                arrays[name]=(mem,n);mem+=n
            else:
                if len(scalars)>=MAX_SCALARS:raise BasicError("52 scalar variable capacity")
                scalars[name]=len(scalars)
            parser.end()
        except ValueError as exc:raise BasicError(f"line {num}: {exc}") from exc
        i+=1
    drawing=False
    while i<len(rows):
        num,tokens=rows[i]
        if len(tokens)!=2 or tokens[0] not in (("name","ON"),("name","DRAW")) or tokens[1][0]!="name":
            raise BasicError(f"line {num}: expected ON or DRAW section")
        kind=tokens[0][1];name=tokens[1][1]
        if kind=="ON":
            if drawing or name not in EVENTS or (name=="ACTION" and not flags&GUI):raise BasicError(f"line {num}: invalid event section")
        else:
            drawing=True
            if name not in ("TEXT","GUI") or not flags&PROFILES[name]:raise BasicError(f"line {num}: invalid DRAW section")
        key=(kind,name)
        if key in sections:raise BasicError(f"line {num}: duplicate section")
        end="ENDON" if kind=="ON" else "ENDDRAW"
        start=i+1;i=start
        while i<len(rows) and rows[i][1]!=[("name",end)]:
            if rows[i][1][0] in (("name","ON"),("name","DRAW"),("name","ENDON"),("name","ENDDRAW")):
                raise BasicError(f"line {rows[i][0]}: expected {end}")
            i+=1
        if i==len(rows):raise BasicError(f"line {num}: missing {end}")
        sections[key]=rows[start:i]
        i+=1
    for mode in ("TEXT","GUI"):
        if flags&PROFILES[mode] and ("DRAW",mode) not in sections:raise BasicError(f"missing DRAW {mode}")
    # Deduplicated literal storage, initialized on START only and inaccessible
    # to source arrays. Compile-time limits fail before executable creation.
    for num,tokens in rows:
        for t in tokens:
            if t[0]=="string":
                try:s=literal(t)
                except BasicError as exc:raise BasicError(f"line {num}: {exc}") from exc
                if s not in strings:
                    if mem+len(s)>MAX_MEMORY:raise BasicError(f"line {num}: literal memory capacity")
                    strings[s]=mem;mem+=len(s)
    def emit_block(body,section,pos=0,depth=0,for_depth=0,stops=()):
        if depth>32:raise BasicError("control nesting limit")
        while pos<len(body):
            num,tokens=body[pos];marker=tokens[0][1] if tokens[0][0]=="name" else ""
            if marker in ("ELSE","ENDIF","WEND","NEXT"):
                if marker not in stops:raise BasicError(f"line {num}: unexpected {marker}")
                if marker!="NEXT" and len(tokens)!=1:raise BasicError(f"line {num}: unexpected trailing tokens")
                return pos,marker
            try:
                line=Line(tokens,p,scalars,arrays,strings,section)
                if line.accept("name","IF"):
                    line.condition();line.require("name","THEN");line.end();skip=p.jump_if_zero()
                    pos,marker=emit_block(body,section,pos+1,depth+1,for_depth,("ELSE","ENDIF"))
                    if marker=="ELSE":
                        done=p.jump();p.patch(skip)
                        pos,marker=emit_block(body,section,pos+1,depth+1,for_depth,("ENDIF",))
                        if marker!="ENDIF":raise BasicError("missing ENDIF")
                        p.patch(done)
                    elif marker=="ENDIF":p.patch(skip)
                    else:raise BasicError("missing ENDIF")
                elif line.accept("name","WHILE"):
                    start=p.position();line.condition();line.end();done=p.jump_if_zero()
                    pos,marker=emit_block(body,section,pos+1,depth+1,for_depth,("WEND",))
                    if marker!="WEND":raise BasicError("missing WEND")
                    p.jump(start);p.patch(done)
                elif line.accept("name","FOR"):
                    if for_depth>=MAX_FOR:raise BasicError("FOR nesting limit 4")
                    name=valid_name(line.take())
                    if name not in scalars:raise BasicError("FOR requires DIM scalar")
                    v=scalars[name];bound=52+for_depth
                    line.require("symbol","=");line.expression();p.store(v)
                    line.require("name","TO");line.expression();line.end();p.store(bound)
                    start=p.position();p.load(v);p.load(bound);p.compare("<=");done=p.jump_if_zero()
                    pos,marker=emit_block(body,section,pos+1,depth+1,for_depth+1,("NEXT",))
                    if marker!="NEXT":raise BasicError("missing NEXT")
                    if body[pos][1]!=[("name","NEXT"),("name",name)]:raise BasicError("NEXT variable mismatch")
                    # Exit when the terminal bound (including +32767) was
                    # reached. Otherwise increment and recheck signed bound.
                    p.load(v);p.load(bound);p.compare("<");last=p.jump_if_zero()
                    p.load(v);p.push(1);p.add();p.store(v);p.jump(start)
                    p.patch(done);p.patch(last)
                else:line.statement()
            except ValueError as exc:raise BasicError(f"line {num}: {exc}") from exc
            pos+=1
        return pos,None
    # Distinct profile entries, shared event logic and persistent locals.
    te=ge=65535;entry=[]
    if flags&TEXT:te=p.position();entry.append(p.jump())
    if flags&GUI:ge=p.position();entry.append(p.jump())
    for fix in entry:p.patch(fix)
    if strings:
        p.sys(32);initialize=p.jump_if_zero();skip=p.jump();p.patch(initialize)
        for s,addr in strings.items():
            for j,c in enumerate(s):p.push(addr+j);p.push(ord(c));p.mstore()
        p.patch(skip)
    for name,value in EVENTS.items():
        key=("ON",name)
        if key in sections:
            p.sys(32);p.push(value);p.compare("==");skip=p.jump_if_zero()
            emit_block(sections[key],name);p.patch(skip)
    p.sys(35)
    if flags==BOTH:
        p.sys(34);p.push(TEXT);p.compare("==");gui=p.jump_if_zero()
        emit_block(sections[("DRAW","TEXT")],"TEXT");seal=p.jump();p.patch(gui)
        emit_block(sections[("DRAW","GUI")],"GUI");p.patch(seal)
    else:
        mode="TEXT" if flags==TEXT else "GUI"
        emit_block(sections[("DRAW",mode)],mode)
    p.sys(39);p._emit(21)
    return p.finish(flags,te,ge,mem,budget)
