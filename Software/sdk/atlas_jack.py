#!/usr/bin/env python3
"""Restricted Jack source -> native ATX2 SDK, separate from full Jack-to-VM."""
import argparse,re,sys
from pathlib import Path
from atlas_os_api import AtlasProgram
class JackError(ValueError):pass
TOKEN=re.compile(r'(?P<comment>//[^\n]*|/\*.*?\*/)|(?P<string>"[^"\r\n]*")|(?P<number>[0-9]+)|(?P<name>[A-Za-z_][A-Za-z0-9_]*)|(?P<symbol>[{}()\[\].,;+\-*/&|<>=~])',re.ASCII|re.S)
RESERVED=frozenset("class constructor function method field static var int char boolean void true false null this let do if else while return AtlasOS".split())
OPS=frozenset(("+","-","&","|","<",">","="))
def tokens(source):
    if not isinstance(source,str) or len(source)>16384 or any(c not in "\r\n\t" and not 32<=ord(c)<=126 for c in source):
        raise JackError("ASCII Jack source at most 16384 bytes required")
    out=[];pos=0
    while pos<len(source):
        if source[pos] in " \t\r\n":pos+=1;continue
        match=TOKEN.match(source,pos)
        if not match:raise JackError(f"invalid token at offset {pos}")
        if match.lastgroup!="comment":out.append((match.lastgroup,match.group()))
        if len(out)>4096:raise JackError("token budget")
        pos=match.end()
    return out
class Parser:
    def __init__(self,source,graphics):
        self.t=tokens(source);self.i=0;self.p=AtlasProgram(graphics=graphics);self.local={};self.graphics=graphics
    def peek(self):return self.t[self.i] if self.i<len(self.t) else ("end","")
    def take(self):
        t=self.peek()
        if t[0]=="end":raise JackError("unexpected end")
        self.i+=1;return t
    def accept(self,value):
        if self.peek()[1]==value and self.peek()[0]!="string":self.i+=1;return True
        return False
    def need(self,value):
        if not self.accept(value):raise JackError(f"expected {value}")
    def name(self):
        kind,n=self.take()
        if kind!="name" or n in RESERVED or len(n)>32 or n.startswith("_"):raise JackError("invalid identifier")
        return n
    def parse(self):
        for v in ("class","Main","{","function","int","main","(",")","{"):self.need(v)
        while self.accept("var"):
            typ=self.take()[1]
            if typ not in ("int","char","boolean"):raise JackError("only scalar locals")
            while True:
                n=self.name()
                if n in self.local or len(self.local)>=64:raise JackError("duplicate or excessive local")
                self.local[n]=len(self.local)
                if not self.accept(","):break
            self.need(";")
        while self.peek()[1]!="return":self.statement(0)
        self.need("return");self.expression(0);self.need(";");self.p.halt()
        self.need("}");self.need("}")
        if self.peek()[0]!="end":raise JackError("only class Main and one function int main()")
        return self.p.to_bytes()
    def block(self,depth):
        if depth>32:raise JackError("control nesting limit")
        self.need("{")
        while self.peek()[1]!="}":self.statement(depth)
        self.need("}")
    def statement(self,depth):
        if self.accept("let"):
            n=self.name()
            if n not in self.local:raise JackError("unknown local")
            self.need("=");self.expression(0);self.need(";");self.p.store(self.local[n])
        elif self.accept("if"):
            self.need("(");self.expression(0);self.need(")")
            skip=self.p.jump_if_zero();self.block(depth+1)
            if self.accept("else"):
                done=self.p.jump();self.p.patch(skip);self.block(depth+1);self.p.patch(done)
            else:self.p.patch(skip)
        elif self.accept("while"):
            start=self.p.position();self.need("(");self.expression(0);self.need(")")
            done=self.p.jump_if_zero();self.block(depth+1);self.p.jump(start);self.p.patch(done)
        elif self.accept("do"):
            self.call(False,0);self.need(";")
        else:raise JackError("unsupported statement (return only at top level)")
    def expression(self,depth):
        if depth>64:raise JackError("expression nesting limit")
        self.term(depth)
        while self.peek()[1] in OPS:
            op=self.take()[1];self.term(depth)
            if op in ("<",">","="):self.p.compare("==" if op=="=" else op)
            else:{"+":self.p.add,"-":self.p.sub,"&":self.p.bit_and,"|":self.p.bit_or}[op]()
    def term(self,depth):
        if depth>64:raise JackError("expression nesting limit")
        if self.accept("-"):self.p.push(0);self.term(depth+1);self.p.sub()
        elif self.accept("~"):self.term(depth+1);self.p.bit_not()
        elif self.accept("("):self.expression(depth+1);self.need(")")
        elif self.accept("true"):self.p.push(65535)
        elif self.accept("false"):self.p.push(0)
        elif self.peek()[1]=="AtlasOS":self.call(True,depth+1)
        else:
            kind,value=self.take()
            if kind=="number":
                if len(value)>5 or int(value)>32767:raise JackError("Jack integer constant 0..32767")
                self.p.push(int(value))
            elif kind=="name" and value in self.local:self.p.load(self.local[value])
            else:raise JackError("unsupported term or unknown local")
    def call(self,as_value,depth):
        self.need("AtlasOS");self.need(".");method=self.name();self.need("(")
        if as_value:
            methods={"version":self.p.os_version,"abiVersion":self.p.abi_version,"capabilities":self.p.capabilities}
            if self.graphics:methods.update(gfxWidth=self.p.gfx_width,gfxHeight=self.p.gfx_height)
            if method not in methods:raise JackError("unknown value intrinsic")
            self.need(")");methods[method]();return
        if method=="printText":
            kind,value=self.take()
            if kind!="string":raise JackError("printText needs literal ASCII")
            self.need(")");self.p.console_write(value[1:-1]+"\n");return
        methods={"putChar":(1,self.p.console_putc),"printInt":(1,self.p.console_print_word),"printWord":(1,lambda:self.p.console_print_word(signed=False))}
        if self.graphics:methods.update(gfxClear=(1,self.p.gfx_clear),fillRect=(5,self.p.fill_rect),present=(0,self.p.present))
        if method not in methods:raise JackError("unknown statement intrinsic")
        count,fn=methods[method]
        for i in range(count):
            if i:self.need(",")
            self.expression(depth+1)
        self.need(")");fn()
def compile_source(source,*,graphics=False):
    return Parser(source,graphics).parse()
def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument("source",type=Path);cli.add_argument("output",type=Path);cli.add_argument("--graphics-reference",action="store_true");args=cli.parse_args()
    try:
        with args.source.open("rb") as f:data=f.read(16385)
        if len(data)>16384:raise JackError("source too large")
        raw=compile_source(data.decode("ascii"),graphics=args.graphics_reference)
        with args.output.open("xb") as f:f.write(raw)
        print(f"AtlasJack ATX2: {(len(raw)-16)//4} instructions -> {args.output.name}")
    except (ValueError,OSError) as exc:
        print(f"AtlasJack ATX2: {exc}",file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
