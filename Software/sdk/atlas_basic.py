#!/usr/bin/env python3
"""Atlas BASIC 0.4: small, structured BASIC dialect -> native ATX2.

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
                   r'(?P<symbol><=|>=|<>|[<>=()+,*-])', re.ASCII)
GRAPHICS_RESERVED=frozenset(('GFXWIDTH','GFXHEIGHT','GFXCLEAR','FILLRECT','PRESENT'))
RESERVED = frozenset(('LET','PRINT','EXIT','REM','OSVERSION','OSABIVER','OSCAPS','ABIVERSION','CAPABILITIES','IF','THEN','ELSE','ENDIF','WHILE','WEND','PUTC','PRINTU'))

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

class BatchProgram(AtlasProgram):
    def __init__(self, *, graphics=False, optimize_mul=True):
        super().__init__(graphics=graphics)
        if type(optimize_mul) is not bool:raise BasicError('optimize_mul must be boolean')
        self.optimize_mul=optimize_mul
    def _mul_literal(self):
        # Only adjacent PUSH instructions can be replaced. Never erase a
        # branch target, even if a future parser emits one into an expression.
        last=len(self._ins)-1
        if last<0 or self._ins[last][0]!=1 or any(
            op in (13,14) and arg==last for op,arg in self._ins):
            return False
        k=self._ins.pop()[1]
        if self._ins and self._ins[-1][0]==1:
            a=self._ins.pop()[1];self.push(a*k&65535);return True
        # The other operand has already been evaluated once.
        if k==0:self.drop();self.push(0);return True
        if k==1:return True
        if k==65535:self.push(0);self.swap();self.sub();return True
        if k&(k-1)==0:
            for _ in range(k.bit_length()-1):self.dup();self.add()
            return True
        self.store(57);self.load(57)
        for bit in bin(k)[3:]:
            self.dup();self.add()
            if bit=='1':self.load(57);self.add()
        return True
    def mul(self):
        """Modulo-word multiplication, bounded to sixteen shift/add rounds.

        Operands are fully evaluated before private slots are touched.
        Slots 57..60 do not overlap numeric print's slots 61..63.
        """
        if self.optimize_mul and self._mul_literal():return
        a,b,mask,result=57,58,59,60
        self.store(b);self.store(a)
        self.push(1);self.store(mask);self.push(0);self.store(result)
        start=self.position()
        self.load(b);self.load(mask);self.bit_and();skip=self.jump_if_zero()
        self.load(result);self.load(a);self.add();self.store(result);self.patch(skip)
        for loc in (a,mask):
            self.load(loc);self.dup();self.add();self.store(loc)
        self.load(mask);done=self.jump_if_zero()
        self.jump(start);self.patch(done);self.load(result)

class _Line:
    def __init__(self,tokens,program,variables,graphics=False,depth=0,variable_limit=64):
        self.tokens=tokens;self.at=0;self.p=program;self.variables=variables;self.graphics=graphics;self.depth=depth;self.variable_limit=variable_limit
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
        self.term(depth)
        while self.peek() in (('symbol','+'),('symbol','-')):
            op=self.take()[1];self.term(depth)
            (self.p.add if op=='+' else self.p.sub)()
    def term(self,depth):
        self.factor(depth)
        while self.accept('symbol','*'):
            self.factor(depth);self.p.mul()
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
    def condition(self):
        self.expression()
        mapping={"=":"==","<>":"!=","<":"<","<=":"<=",">":">",">=":">="}
        if self.peek()[0]=='symbol' and self.peek()[1] in mapping:
            op=self.take()[1];self.expression();self.p.compare(mapping[op])
    def statement(self):
        if self.accept('name','PRINT'):
            if self.peek()[0]=='string':
                _,value=self.take()
                self.end();self.p.console_write(value[1:-1].replace('""','"')+'\n')
            else:self.expression();self.end();self.p.console_print_word()
        elif self.accept('name','PRINTU'):
            self.expression();self.end();self.p.console_print_word(signed=False)
        elif self.accept('name','PUTC'):
            self.expression();self.end();self.p.console_putc()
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
            if self.depth:raise BasicError('EXIT is only allowed at top level')
            self.expression();self.end();self.p.halt();return True
        else:
            self.accept('name','LET')
            kind,name=self.take()
            if kind!='name' or name in RESERVED or (self.graphics and name in GRAPHICS_RESERVED) or len(name)>32:
                raise BasicError('invalid variable name')
            self.require('symbol','=');self.expression();self.end()
            if name not in self.variables:
                if self.depth:raise BasicError('initialize variables before control blocks')
                if len(self.variables)>=self.variable_limit:raise BasicError('local variable capacity')
                self.variables[name]=len(self.variables)
            self.p.store(self.variables[name])
        return False

def compile_source(source, *, graphics=False, optimize_mul=True):
    if (not isinstance(source,str) or len(source)>16384 or
        any(not(c in '\t\r\n' or 32<=ord(c)<=126) for c in source)):
        raise BasicError('source must be ASCII text, at most 16384 bytes')
    program=BatchProgram(graphics=graphics,optimize_mul=optimize_mul);variables={};ended=False;token_count=0;lines=[]
    for number,line in enumerate(source.splitlines(),1):
        line=line.strip(' \t')
        if not line or line.startswith("'") or re.match(r'^REM(?:[ \t]|$)',line,re.IGNORECASE):continue
        try:
            tokens=tokenize(line);token_count+=len(tokens)
            if token_count>4096:raise BasicError('source complexity limit')
            lines.append((number,tokens))
        except ValueError as exc:raise BasicError(f'line {number}: {exc}') from exc
    variable_limit=57 if any(('symbol','*') in tokens for _,tokens in lines) else 64
    def block(pos,depth=0,stops=()):
        nonlocal ended
        if depth>32:raise BasicError('control nesting limit')
        while pos<len(lines):
            number,tokens=lines[pos]
            marker=tokens[0][1] if tokens[0][0]=='name' else ''
            if marker in ('ELSE','ENDIF','WEND'):
                if marker not in stops or len(tokens)!=1:raise BasicError(f'line {number}: unexpected {marker}')
                return pos,marker
            try:
                if ended:raise BasicError('no statements after EXIT')
                parser=_Line(tokens,program,variables,graphics,depth,variable_limit)
                if parser.accept('name','IF'):
                    parser.condition();parser.require('name','THEN');parser.end()
                    skip=program.jump_if_zero()
                    pos,marker=block(pos+1,depth+1,('ELSE','ENDIF'))
                    if marker=='ELSE':
                        done=program.jump();program.patch(skip)
                        pos,marker=block(pos+1,depth+1,('ENDIF',))
                        if marker!='ENDIF':raise BasicError('missing ENDIF')
                        program.patch(done)
                    elif marker=='ENDIF':program.patch(skip)
                    else:raise BasicError('missing ENDIF')
                elif parser.accept('name','WHILE'):
                    start=program.position();parser.condition();parser.end()
                    done=program.jump_if_zero()
                    pos,marker=block(pos+1,depth+1,('WEND',))
                    if marker!='WEND':raise BasicError('missing WEND')
                    program.jump(start);program.patch(done)
                else:ended=parser.statement()
            except ValueError as exc:raise BasicError(f'line {number}: {exc}') from exc
            pos+=1
        return pos,None
    block(0)
    try:
        if not ended:program.push(0);program.halt()
        return program.to_bytes()
    except ValueError as exc:raise BasicError(str(exc)) from exc

def main(argv=None):
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path);cli.add_argument('output',type=Path)
    cli.add_argument('--graphics-reference',action='store_true',help='emit draft SYS 5..9; requires future graphics ROM')
    cli.add_argument('--app',action='store_true',help='compile an APP TEXT/GUI/BOTH program to ATX3')
    cli.add_argument('--budget',type=int,default=None,help='ATX3 event instruction budget (default 32767)')
    cli.add_argument('--no-optimize-mul',action='store_true',help='ATX2 multiplication baseline for cycle comparison')
    args=cli.parse_args(argv)
    try:
        with args.source.open('rb') as stream:raw=stream.read(16385)
        if len(raw)>16384:raise BasicError('source too large')
        if args.app:
            if args.graphics_reference:raise BasicError('--app and --graphics-reference are mutually exclusive')
            if args.no_optimize_mul:raise BasicError('--no-optimize-mul is only for ATX2 batch programs')
            from atlas_basic_app import compile_app
            data=compile_app(raw.decode('ascii'),budget=32767 if args.budget is None else args.budget)
        else:
            if args.budget is not None:raise BasicError('--budget requires --app')
            data=compile_source(raw.decode('ascii'),graphics=args.graphics_reference,optimize_mul=not args.no_optimize_mul)
        with args.output.open('xb') as stream:stream.write(data)
        print(f'Atlas BASIC: {(len(data)-(24 if args.app else 16))//4} instructions -> {args.output.name}')
    except (ValueError,OSError) as exc:
        print(f'Atlas BASIC: {exc}',file=sys.stderr);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
