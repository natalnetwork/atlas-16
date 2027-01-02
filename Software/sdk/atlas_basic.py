#!/usr/bin/env python3
"""Atlas BASIC 0.7: small, structured BASIC dialect -> native ATX2.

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
                   r'(?P<symbol><=|>=|<>|[<>=()+,*/-])', re.ASCII)
GRAPHICS_RESERVED=frozenset(('GFXWIDTH','GFXHEIGHT','GFXCLEAR','FILLRECT','PRESENT'))
RESERVED = frozenset(('LET','PRINT','EXIT','REM','OSVERSION','OSABIVER','OSCAPS','ABIVERSION','CAPABILITIES','IF','THEN','ELSE','ENDIF','WHILE','WEND','PUTC','PRINTU','FOR','NEXT','DIM'))

def tokenize(line):
    tokens=[];at=0
    while at<len(line):
        if line[at] in ' \t':
            at+=1;continue
        match=TOKEN.match(line,at)
        if not match:
            raise BasicError(f'invalid token at column {at+1}')
        kind=match.lastgroup;value=match.group()
        if kind=='name' and value.upper() in ('MOD','TO','STEP') and at>0 and line[at-1] in ' \t' and match.end()<len(line) and line[match.end()] in ' \t':
            kind=value.lower()+'word'
        tokens.append((kind,value.upper() if kind in ('name','modword','toword','stepword') else value))
        if len(tokens)>4096:raise BasicError('source complexity limit')
        at=match.end()
    return tokens

class BatchProgram(AtlasProgram):
    def __init__(self, *, graphics=False, optimize_mul=True):
        super().__init__(graphics=graphics)
        if type(optimize_mul) is not bool:raise BasicError('optimize_mul must be boolean')
        self.optimize_mul=optimize_mul
        self.div_calls=[];self.exit_calls=[];self.end_branch=None
        self.arrays={};self.next_user_slot=0
    def allocate(self,count,limit):
        if self.next_user_slot+count>limit:raise BasicError('local variable capacity (including arrays)')
        base=self.next_user_slot;self.next_user_slot+=count
        return base
    def check_array_index(self,count):
        # Word indices are unsigned for this bound: negative signed
        # indices are 0x8000..FFFF and therefore rejected as well.
        self.dup();self.push(0x8000);self.xor()
        self.push(count^0x8000);self.compare('<');bad=self.jump_if_zero()
        valid=self.jump();self.patch(bad)
        trap=self.position();self.drop();self.jump(trap);self.patch(valid)
    def indexed_access(self,layout,*,write=False,checked=False):
        # Stack: [index] for read, [value,index] for write.
        # A balanced comparison tree limits runtime to log2(count)
        # without indirect-memory opcodes or private scratch slots.
        base,count=layout
        if not checked:self.check_array_index(count)
        done=[]
        def tree(lo,hi):
            if hi-lo==1:
                self.drop()
                if write:self.store(base+lo)
                else:self.load(base+lo)
                done.append(self.jump());return
            mid=(lo+hi)//2
            self.dup();self.push(mid);self.compare('<');right=self.jump_if_zero()
            tree(lo,mid);self.patch(right);tree(mid,hi)
        tree(0,count)
        for branch in done:self.patch(branch)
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


    def div(self,remainder=False):
        """Consume two stacked words using one bounded shared divider."""
        ident=len(self.div_calls)+1+(0x8000 if remainder else 0)
        self.push(ident);self.store(54);branch=self.jump()
        self.div_calls.append((branch,ident,self.position()))
    def _emit_divider(self):
        """Sixteen restoring rounds; exact quotient/remainder sign policy."""
        for branch,_,_ in self.div_calls:self.patch(branch)
        ret,dividend,divisor,rem,quo,mask,signs=54,55,56,57,58,59,60
        def double(i):self.load(i);self.dup();self.add();self.store(i)
        def negate(i):self.push(0);self.load(i);self.sub();self.store(i)
        self.store(divisor);self.store(dividend)
        self.load(divisor);zero=self.jump_if_zero();ready=self.jump()
        self.patch(zero)
        # Existing ATX2 VM's transaction fails on underflow; no buffered
        # output survives division by zero, including nested expressions.
        trap=self.position();self.drop();self.jump(trap);self.patch(ready)
        self.push(0);self.store(signs)
        self.load(dividend);self.push(0x8000);self.bit_and();positive=self.jump_if_zero()
        negate(dividend);self.push(3);self.store(signs);self.patch(positive)
        self.load(divisor);self.push(0x8000);self.bit_and();positive=self.jump_if_zero()
        negate(divisor);self.load(signs);self.push(1);self.xor();self.store(signs);self.patch(positive)
        self.push(0);self.store(rem);self.push(0);self.store(quo)
        self.push(1);self.store(mask)
        start=self.position()
        double(rem);double(quo)
        self.load(dividend);self.push(0x8000);self.bit_and();skip=self.jump_if_zero()
        self.load(rem);self.push(1);self.add();self.store(rem);self.patch(skip)
        double(dividend)
        # Order unsigned magnitudes using the VM's signed comparison.
        self.load(divisor);self.push(0x8000);self.xor()
        self.load(rem);self.push(0x8000);self.xor()
        self.compare('<=');skip=self.jump_if_zero()
        self.load(rem);self.load(divisor);self.sub();self.store(rem)
        self.load(quo);self.push(1);self.add();self.store(quo);self.patch(skip)
        double(mask);self.load(mask);done=self.jump_if_zero();self.jump(start);self.patch(done)
        self.load(ret);self.push(0x8000);self.bit_and();quotient=self.jump_if_zero()
        self.load(signs);self.push(2);self.bit_and();positive=self.jump_if_zero()
        negate(rem);self.patch(positive);self.load(rem);dispatch=self.jump()
        self.patch(quotient)
        self.load(signs);self.push(1);self.bit_and();positive=self.jump_if_zero()
        negate(quo);self.patch(positive);self.load(quo);self.patch(dispatch)
        # Return only to an exact emitted call site; invalid dispatch traps.
        for _,ident,target in self.div_calls:
            self.load(ret);self.push(ident);self.compare('==');skip=self.jump_if_zero()
            self.jump(target);self.patch(skip)
        self.jump(trap)
    def conditional_exit(self):
        self.exit_calls.append(self.jump())
    def halt(self):
        if self.div_calls or self.exit_calls:self.end_branch=self.jump()
        else:super().halt()
    def finish_batch(self):
        if self.end_branch is not None:
            if self.div_calls:self._emit_divider()
            self.patch(self.end_branch)
            for branch in self.exit_calls:self.patch(branch)
            super().halt()
        return self.to_bytes()

class _Line:
    def __init__(self,tokens,program,variables,graphics=False,depth=0,variable_limit=64):
        self.tokens=tokens;self.at=0;self.p=program;self.variables=variables;self.graphics=graphics;self.depth=depth;self.variable_limit=variable_limit
    def peek(self):
        return self.tokens[self.at] if self.at<len(self.tokens) else ('end','')
    def take(self):
        token=self.peek()
        if token[0]=='end':raise BasicError('unexpected end of line')
        self.at+=1;return ('name',token[1]) if token[0] in ('modword','toword','stepword') else token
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
        while self.peek() in (('symbol','*'),('symbol','/'),('modword','MOD')):
            op=self.take()[1];self.factor(depth)
            if op=='*':self.p.mul()
            else:
                if self.p.next_user_slot>54:raise BasicError('local variable capacity (division reserves slots 54..60)')
                self.p.div(remainder=op=='MOD')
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
                elif self.accept('symbol','('):
                    if value not in self.p.arrays:raise BasicError('unknown array')
                    start=self.p.position();self.expression(depth+1);self.require('symbol',')')
                    base,count=self.p.arrays[value];literal=self.p._ins[start:]
                    if len(literal)==1 and literal[0][0]==1 and literal[0][1]<count:
                        self.p.drop();self.p.load(base+literal[0][1])
                    else:self.p.indexed_access((base,count))
                elif value in self.variables:self.p.load(self.variables[value])
                else:raise BasicError('unknown variable or unsupported intrinsic')
            else:raise BasicError('word expression required')
    def condition(self):
        self.expression()
        mapping={"=":"==","<>":"!=","<":"<","<=":"<=",">":">",">=":">="}
        if self.peek()[0]=='symbol' and self.peek()[1] in mapping:
            op=self.take()[1];self.expression();self.p.compare(mapping[op])
    def statement(self):
        if self.accept('name','DIM'):
            if self.depth:raise BasicError('DIM is a top-level declaration in batch compiler')
            kind,name=self.take()
            if kind!='name' or len(name)!=1 or name in self.p.arrays:raise BasicError('DIM requires a new single-letter array')
            self.require('symbol','(');kind,count=self.take();self.require('symbol',')');self.end()
            if kind!='number' or len(count)>2 or not 1<=int(count)<=32:raise BasicError('DIM count must be a literal 1..32')
            count=int(count);base=self.p.allocate(count,min(self.variable_limit,54 if self.p.div_calls else 64));self.p.arrays[name]=(base,count)
            for i in range(count):self.p.push(0);self.p.store(base+i)
        elif self.accept('name','PRINT'):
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
            self.expression();self.end()
            if self.depth:
                self.p.conditional_exit();return False
            self.p.halt();return True
        else:
            self.accept('name','LET')
            kind,name=self.take()
            if kind!='name' or name in RESERVED or (self.graphics and name in GRAPHICS_RESERVED) or len(name)>32:
                raise BasicError('invalid variable name')
            if self.accept('symbol','('):
                if name not in self.p.arrays:raise BasicError('unknown array')
                layout=self.p.arrays[name];start=self.p.position();self.expression();self.require('symbol',')')
                literal=self.p._ins[start:];direct=len(literal)==1 and literal[0][0]==1 and literal[0][1]<layout[1]
                if direct:self.p.drop()
                else:self.p.check_array_index(layout[1])
                self.require('symbol','=');self.expression();self.end()
                if direct:self.p.store(layout[0]+literal[0][1])
                else:self.p.swap();self.p.indexed_access(layout,write=True,checked=True)
                return False
            self.require('symbol','=');self.expression();self.end()
            if name not in self.variables:
                if self.depth:raise BasicError('initialize variables before control blocks')
                self.variables[name]=self.p.allocate(1,min(self.variable_limit,54 if self.p.div_calls else 64))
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
    variable_limit=(54 if any(('symbol','/') in tokens for _,tokens in lines) else
                    57 if any(('symbol','*') in tokens for _,tokens in lines) else 64)
    if any(tokens[0]==('name','FOR') for _,tokens in lines):variable_limit=min(variable_limit,45)
    def block(pos,depth=0,stops=(),for_depth=0):
        nonlocal ended
        if depth>32:raise BasicError('control nesting limit')
        while pos<len(lines):
            number,tokens=lines[pos]
            marker=tokens[0][1] if tokens[0][0]=='name' else ''
            if marker in ('ELSE','ENDIF','WEND','NEXT'):
                if marker not in stops or (marker!='NEXT' and len(tokens)!=1):raise BasicError(f'line {number}: unexpected {marker}')
                return pos,marker
            try:
                if ended:raise BasicError('no statements after EXIT')
                parser=_Line(tokens,program,variables,graphics,depth,variable_limit)
                if parser.accept('name','IF'):
                    parser.condition();parser.require('name','THEN');parser.end()
                    skip=program.jump_if_zero()
                    pos,marker=block(pos+1,depth+1,('ELSE','ENDIF'),for_depth)
                    if marker=='ELSE':
                        done=program.jump();program.patch(skip)
                        pos,marker=block(pos+1,depth+1,('ENDIF',),for_depth)
                        if marker!='ENDIF':raise BasicError('missing ENDIF')
                        program.patch(done)
                    elif marker=='ENDIF':program.patch(skip)
                    else:raise BasicError('missing ENDIF')
                elif parser.accept('name','WHILE'):
                    start=program.position();parser.condition();parser.end()
                    done=program.jump_if_zero()
                    pos,marker=block(pos+1,depth+1,('WEND',),for_depth)
                    if marker!='WEND':raise BasicError('missing WEND')
                    program.jump(start);program.patch(done)
                elif parser.accept('name','FOR'):
                    if for_depth>=4:raise BasicError('FOR nesting limit 4')
                    kind,name=parser.take()
                    if kind!='name' or name in RESERVED or (graphics and name in GRAPHICS_RESERVED) or len(name)>32:
                        raise BasicError('invalid FOR variable')
                    parser.require('symbol','=');parser.expression()
                    if name not in variables:
                        if depth:raise BasicError('initialize nested FOR variables before control blocks')
                        variables[name]=program.allocate(1,variable_limit)
                    v=variables[name];bound=46+2*for_depth;step=bound+1;candidate=45
                    program.store(v)
                    parser.require('toword','TO');parser.expression();program.store(bound)
                    explicit=parser.accept('stepword','STEP')
                    if explicit:
                        parser.expression();program.store(step)
                        program.load(step);zero=program.jump_if_zero();valid=program.jump()
                        program.patch(zero);trap=program.position();program.drop();program.jump(trap);program.patch(valid)
                    parser.end()
                    start=program.position()
                    if explicit:
                        program.load(step);program.push(0);program.compare('<');positive=program.jump_if_zero()
                        program.load(v);program.load(bound);program.compare('>=');test=program.jump()
                        program.patch(positive);program.load(v);program.load(bound);program.compare('<=');program.patch(test)
                    else:program.load(v);program.load(bound);program.compare('<=')
                    done=program.jump_if_zero()
                    pos,marker=block(pos+1,depth+1,('NEXT',),for_depth+1)
                    if marker!='NEXT':raise BasicError('missing NEXT')
                    if lines[pos][1]!=[('name','NEXT'),('name',name)]:raise BasicError('NEXT variable mismatch')
                    if explicit:
                        program.load(v);program.load(step);program.add();program.store(candidate)
                        program.load(step);program.push(0);program.compare('<');positive=program.jump_if_zero()
                        exits=[]
                        for left,right,relation in ((v,bound,'>'),(candidate,v,'<'),(candidate,bound,'>=')):
                            program.load(left);program.load(right);program.compare(relation);exits.append(program.jump_if_zero())
                        advance=program.jump();program.patch(positive)
                        for left,right,relation in ((v,bound,'<'),(candidate,v,'>'),(candidate,bound,'<=')):
                            program.load(left);program.load(right);program.compare(relation);exits.append(program.jump_if_zero())
                        program.patch(advance);program.load(candidate);program.store(v);program.jump(start)
                        for fix in exits:program.patch(fix)
                    else:
                        program.load(v);program.load(bound);program.compare('<');last=program.jump_if_zero()
                        program.load(v);program.push(1);program.add();program.store(v);program.jump(start)
                        program.patch(last)
                    program.patch(done)
                else:ended=parser.statement()
            except ValueError as exc:raise BasicError(f'line {number}: {exc}') from exc
            pos+=1
        return pos,None
    block(0)
    try:
        if not ended:program.push(0);program.halt()
        return program.finish_batch()
    except ValueError as exc:raise BasicError(str(exc)) from exc

def main(argv=None):
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path);cli.add_argument('output',type=Path)
    cli.add_argument('--graphics-reference',action='store_true',help='emit draft SYS 5..9; requires future graphics ROM')
    cli.add_argument('--app',action='store_true',help='compile an APP TEXT/GUI/BOTH program to ATX3')
    cli.add_argument('--budget',type=int,default=None,help='ATX3 event instruction budget (default 32767)')
    cli.add_argument('--compact-bounds',action='store_true',help='opt-in compact ATX3 array and buffer bounds')
    cli.add_argument('--compact-formatter',action='store_true',help='opt-in smaller ATX3 decimal formatter')
    cli.add_argument('--fast-formatter',action='store_true',help='opt-in faster unrolled ATX3 decimal formatter')
    cli.add_argument('--no-optimize-mul',action='store_true',help='ATX2 multiplication baseline for cycle comparison')
    args=cli.parse_args(argv)
    try:
        with args.source.open('rb') as stream:raw=stream.read(16385)
        if len(raw)>16384:raise BasicError('source too large')
        if args.app:
            if args.graphics_reference:raise BasicError('--app and --graphics-reference are mutually exclusive')
            if args.no_optimize_mul:raise BasicError('--no-optimize-mul is only for ATX2 batch programs')
            from atlas_basic_app import compile_app
            data=compile_app(raw.decode('ascii'),budget=32767 if args.budget is None else args.budget,compact_bounds=args.compact_bounds,compact_formatter=args.compact_formatter,fast_formatter=args.fast_formatter)
        else:
            if args.budget is not None:raise BasicError('--budget requires --app')
            if args.compact_bounds:raise BasicError('--compact-bounds requires --app')
            if args.compact_formatter:raise BasicError('--compact-formatter requires --app')
            if args.fast_formatter:raise BasicError('--fast-formatter requires --app')
            data=compile_source(raw.decode('ascii'),graphics=args.graphics_reference,optimize_mul=not args.no_optimize_mul)
        with args.output.open('xb') as stream:stream.write(data)
        print(f'Atlas BASIC: {(len(data)-(24 if args.app else 16))//4} instructions -> {args.output.name}')
    except (ValueError,OSError) as exc:
        print(f'Atlas BASIC: {exc}',file=sys.stderr);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
