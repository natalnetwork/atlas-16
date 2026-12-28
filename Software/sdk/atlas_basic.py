#!/usr/bin/env python3
"""Atlas BASIC 0.1: small, structured BASIC dialect -> native ATX2.

It parses source on the host as data. No eval, host imports, host I/O
instructions or native BASIC interpreter on the Atlas16 are implied.
"""
import argparse
import re
import sys
from pathlib import Path
from atlas_os_api import AtlasProgram

class BasicError(ValueError):
    """Invalid source, unsupported construct or exceeded Atlas16 limit."""

TOKEN = re.compile(r'(?P<string>"(?:[^"\r\n]|"")*")|'
                   r'(?P<number>[0-9]+)|(?P<name>[A-Za-z][A-Za-z0-9_]*)|'
                   r'(?P<symbol>[=()+,-])', re.ASCII)
GRAPHICS_RESERVED=frozenset(('GFXWIDTH','GFXHEIGHT','GFXCLEAR','FILLRECT','PRESENT'))
RESERVED = frozenset(('LET','PRINT','EXIT','REM','OSVERSION','OSABIVER','OSCAPS','ABIVERSION','CAPABILITIES'))

def tokenize(line):
    tokens=[];at=0
    while at<len(line):
        if line[at] in ' \t':
            at+=1;continue
        match=TOKEN.match(line,at)
        if not match:
            raise BasicError(f'invalid token at column {at+1}')
        kind=match.lastgroup;value=match.group()
        tokens.append((kind,value.upper() if kind=='name' else value))
        if len(tokens)>4096:raise BasicError('source complexity limit')
        at=match.end()
    return tokens

class _Line:
    def __init__(self,tokens,program,variables,graphics=False):
        self.tokens=tokens;self.at=0;self.p=program;self.variables=variables;self.graphics=graphics
    def peek(self):
        return self.tokens[self.at] if self.at<len(self.tokens) else ('end','')
    def take(self):
        token=self.peek()
        if token[0]=='end':raise BasicError('unexpected end of line')
        self.at+=1;return token
    def accept(self,kind,value):
        if self.peek()==(kind,value):
            self.at+=1;return True
        return False
    def require(self,kind,value):
        if not self.accept(kind,value):raise BasicError(f'expected {value}')
    def end(self):
        if self.peek()[0]!='end':raise BasicError('unexpected trailing token')
    def expression(self,depth=0):
        self.factor(depth)
        while self.peek() in (('symbol','+'),('symbol','-')):
            op=self.take()[1];self.factor(depth)
            (self.p.add if op=='+' else self.p.sub)()
    def factor(self,depth):
        if depth>48:raise BasicError('expression nesting limit')
        if self.accept('symbol','-'):
            self.p.push(0);self.factor(depth+1);self.p.sub()
        elif self.accept('symbol','('):
            self.expression(depth+1);self.require('symbol',')')
        else:
            kind,value=self.take()
            if kind=='number':
                if len(value)>5 or int(value)>65535:raise BasicError('16-bit decimal word required')
                self.p.push(int(value))
            elif kind=='name':
                queries={'OSVERSION':self.p.os_version,'OSABIVER':self.p.abi_version,
                         'OSCAPS':self.p.capabilities,'ABIVERSION':self.p.abi_version,
                         'CAPABILITIES':self.p.capabilities}
                if self.graphics:queries.update(GFXWIDTH=self.p.gfx_width,GFXHEIGHT=self.p.gfx_height)
                if value in queries:
                    self.require('symbol','(');self.require('symbol',')');queries[value]()
                elif value in self.variables:self.p.load(self.variables[value])
                else:raise BasicError('unknown variable or unsupported intrinsic')
            else:raise BasicError('word expression required')
    def statement(self):
        if self.accept('name','PRINT'):
            kind,value=self.take()
            if kind!='string':raise BasicError('PRINT requires a literal')
            self.end();self.p.console_write(value[1:-1].replace('""','"')+'\n')
        elif self.graphics and self.accept('name','GFXCLEAR'):
            self.expression();self.end();self.p.gfx_clear()
        elif self.graphics and self.accept('name','FILLRECT'):
            for i in range(5):
                if i:self.require('symbol',',')
                self.expression()
            self.end();self.p.fill_rect()
        elif self.graphics and self.accept('name','PRESENT'):
            self.end();self.p.present()
        elif self.accept('name','EXIT'):
            self.expression();self.end();self.p.halt();return True
        else:
            self.accept('name','LET')
            kind,name=self.take()
            if kind!='name' or name in RESERVED or (self.graphics and name in GRAPHICS_RESERVED) or len(name)>32:
                raise BasicError('invalid variable name')
            self.require('symbol','=');self.expression();self.end()
            if name not in self.variables:
                if len(self.variables)==64:raise BasicError('local variable capacity')
                self.variables[name]=len(self.variables)
            self.p.store(self.variables[name])
        return False

def compile_source(source, *, graphics=False):
    if (not isinstance(source,str) or len(source)>16384 or
        any(not(c in '\t\r\n' or 32<=ord(c)<=126) for c in source)):
        raise BasicError('source must be ASCII text, at most 16384 bytes')
    program=AtlasProgram(graphics=graphics);variables={};ended=False;token_count=0
    for number,line in enumerate(source.splitlines(),1):
        line=line.strip(' \t')
        if not line or line.startswith("'") or re.match(r'^REM(?:[ \t]|$)',line,re.IGNORECASE):
            continue
        try:
            if ended:raise BasicError('no statements after EXIT')
            tokens=tokenize(line);token_count+=len(tokens)
            if token_count>4096:raise BasicError('source complexity limit')
            ended=_Line(tokens,program,variables,graphics).statement()
        except ValueError as exc:
            raise BasicError(f'line {number}: {exc}') from exc
    try:
        if not ended:program.push(0);program.halt()
        return program.to_bytes()
    except ValueError as exc:raise BasicError(str(exc)) from exc

def main(argv=None):
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path);cli.add_argument('output',type=Path)
    cli.add_argument('--graphics-reference',action='store_true',help='emit draft SYS 5..9; requires future graphics ROM')
    args=cli.parse_args(argv)
    try:
        with args.source.open('rb') as stream:raw=stream.read(16385)
        if len(raw)>16384:raise BasicError('source too large')
        data=compile_source(raw.decode('ascii'),graphics=args.graphics_reference)
        with args.output.open('xb') as stream:stream.write(data)
        print(f'Atlas BASIC: {(len(data)-16)//4} instructions -> {args.output.name}')
    except (ValueError,OSError) as exc:
        print(f'Atlas BASIC: {exc}',file=sys.stderr);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
