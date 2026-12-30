#!/usr/bin/env python3
"""Atlas C 0.10: bounded C syntax cross-compiler, not full ANSI C.

Parse source as data with pycparser; no file preprocessor or host
execution. Emit the common AtlasOS ATX2 instruction stream.
"""
import argparse,re,sys
from pathlib import Path
from atlas_os_api import AtlasProgram
class DialectError(ValueError):pass

# Preserve quoted literals when stripping comments, retaining line breaks.
_COMMENT=re.compile(r"""("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')|//[^\n]*|/\*.*?\*/""",re.S)
_INCLUDE=re.compile(r'^\s*#\s*include\s*"(?P<name>atlasos\.h|atlasos_graphics_draft\.h)"\s*$')
_INT=re.compile(r'(0[xX][0-9a-fA-F]+|0[0-7]*|[1-9][0-9]*)([uU]?)$')
_TYPES={('int',),('signed',),('signed','int'),('unsigned',),('unsigned','int'),('uint16_t',),('int16_t',)}
_ESCAPES={'n':10,'r':13,'t':9,'0':0,'\\':92,"'":39,'"':34,'?':63}

def compile_source(source,*,graphics=False,shared_calls=False,fast_shared_calls=False):
    if not isinstance(source,str) or len(source.encode('utf-8'))>16384:
        raise DialectError('source too large or not text')
    try:
        from pycparser import c_ast,CParser
        from pycparser.c_parser import ParseError
    except ImportError as e:raise DialectError('Atlas C requires pycparser 3.00') from e
    source=_COMMENT.sub(lambda m:m.group(1) if m.group(1) else '\n'*m.group(0).count('\n')+' ',source)
    headers=set();lines=[]
    for line in source.splitlines():
        if line.lstrip().startswith('#'):
            match=_INCLUDE.fullmatch(line)
            if not match or match['name'] in headers:raise DialectError('only known AtlasOS include contracts once')
            name=match['name']
            if name=='atlasos_graphics_draft.h' and not graphics:raise DialectError('graphics profile not enabled')
            headers.add(name);lines.append('')
        else:lines.append(line)
    try:
        tree=CParser().parse('typedef unsigned int uint16_t; typedef int int16_t;\n'+'\n'.join(lines))
    except (ParseError,ValueError,RecursionError) as e:raise DialectError('invalid or unsupported C syntax') from e
    work=[tree];count=0;arithmetic=False;division=False
    while work:
        n=work.pop();count+=1
        if isinstance(n,(c_ast.BinaryOp,c_ast.Assignment)):
            if n.op in ('*','<<','>>','*=','<<=','>>='):arithmetic=True
            if n.op in ('/','%','/=','%='):division=True
        if count>4096:raise DialectError('source complexity limit')
        work.extend(child for _,child in n.children())
    if not 3<=len(tree.ext)<=11 or any(not isinstance(x,c_ast.FuncDef) for x in tree.ext[2:]):
        raise DialectError('main and at most eight helper definitions; no globals or prototypes')
    definitions={};functions={}
    def private_name(name):
        return (isinstance(name,str) and name.isascii() and not name.startswith(('_','atlasos_'))
                and name not in ('main','uint16_t','int16_t'))
    def unsigned_type(t):
        return 'unsigned' in t.type.names or 'uint16_t' in t.type.names
    def word_type(t):
        return (isinstance(t,c_ast.TypeDecl) and not t.quals and
                isinstance(t.type,c_ast.IdentifierType) and tuple(t.type.names) in _TYPES)
    for definition in tree.ext[2:]:
        d=definition.decl;fn=d.type
        if (d.name in definitions or d.storage or d.quals or d.funcspec or d.align or d.init or
                definition.param_decls or not isinstance(fn,c_ast.FuncDecl) or not word_type(fn.type) or
                not isinstance(fn.args,c_ast.ParamList)):
            raise DialectError('unique typed function definitions required')
        params=fn.args.params
        noargs=(len(params)==1 and isinstance(params[0],c_ast.Typename) and
                not params[0].quals and isinstance(params[0].type,c_ast.TypeDecl) and
                not params[0].type.quals and isinstance(params[0].type.type,c_ast.IdentifierType) and
                params[0].type.type.names==['void'])
        if d.name=='main':
            if not noargs or fn.type.type.names!=['int']:
                raise DialectError('exactly int main(void) required')
        else:
            if not private_name(d.name):raise DialectError('invalid helper name')
            named=[] if noargs else params
            if len(named)>4:raise DialectError('helper parameter limit: four words')
            names=set();layout=[]
            for q in named:
                if (not isinstance(q,c_ast.Decl) or not private_name(q.name) or q.name in names or
                        q.storage or q.quals or q.funcspec or q.align or q.init or q.bitsize or not word_type(q.type)):
                    raise DialectError('unique named 16-bit parameters required')
                names.add(q.name);layout.append((q.name,unsigned_type(q.type)))
            functions[d.name]=(definition,layout,unsigned_type(fn.type))
        definitions[d.name]=definition
    if 'main' not in definitions:raise DialectError('exactly int main(void) required')
    if any(name in functions for _,layout,_ in functions.values() for name,_ in layout):
        raise DialectError('parameter shadows helper name')
    main=definitions['main']
    p=AtlasProgram(graphics=graphics);locals_={};arrays={};next_slot=0;unsigned_locals=set();ended=False;statements=False;loops=[]
    active=[];used=set();return_jumps=[]
    # Shared lowering is deliberately opt-in. The old inline emitter remains
    # byte-identical. Each nonrecursive function has one disjoint local frame
    # and a finite return-site ID; all machine branch targets remain static.
    shared_frames={}
    if type(shared_calls) is not bool:raise DialectError('shared_calls must be boolean')
    if type(fast_shared_calls) is not bool:raise DialectError('fast_shared_calls must be boolean')
    shared_calls=shared_calls or fast_shared_calls
    if shared_calls and functions:
        edges={}
        for name,definition in definitions.items():
            targets=set();pending=[definition.body]
            while pending:
                node=pending.pop()
                if isinstance(node,c_ast.FuncCall) and isinstance(node.name,c_ast.ID) and node.name.name in functions:
                    targets.add(node.name.name)
                pending.extend(child for _,child in node.children())
            edges[name]=targets
        reachable=set()
        def visit(name,path):
            if name in path or len(path)>8:raise DialectError('recursive helper or maximum call depth')
            if name!='main':reachable.add(name)
            for target in edges[name]:visit(target,path+(name,))
        visit('main',())
        if reachable!=set(functions):raise DialectError('all helper definitions must be reachable from main')
    def allocate(count):
        nonlocal next_slot
        if next_slot+count>(55 if division else 57 if arithmetic else 64):
            raise DialectError('local variable limit: division reserves slots 55..60' if division else 'local variable limit: arithmetic reserves slots 57..60' if arithmetic else 'local variable limit: 64')
        base=next_slot;next_slot+=count
        return base
    def value(n):
        if n.type=='char':
            raw=n.value
            if len(raw)==3 and raw[0]==raw[-1]=="'" and ord(raw[1])<128:return ord(raw[1])
            if len(raw)==4 and raw[0]==raw[-1]=="'" and raw[1]=='\\' and raw[2] in _ESCAPES:return _ESCAPES[raw[2]]
            raise DialectError('single ASCII character or supported escape required')
        if n.type not in ('int','unsigned int'):raise DialectError('16-bit integer literal required')
        m=_INT.fullmatch(n.value)
        if not m:raise DialectError('invalid integer literal')
        raw=m[1]
        return int(raw,16 if raw.lower().startswith('0x') else 8 if raw.startswith('0') else 10)
    def call_parts(n):
        if not isinstance(n,c_ast.FuncCall) or not isinstance(n.name,c_ast.ID):
            raise DialectError('only intrinsic calls permitted')
        if n.name.name not in functions and not headers:raise DialectError('include AtlasOS contract first')
        args=[] if n.args is None else n.args.exprs
        return n.name.name,args
    # All arithmetic operands are fully evaluated on the VM stack before
    # these private slots are used. Nested expressions can therefore reuse
    # the same four words, disjoint from numeric print's slots 61..63.
    def word_arithmetic(op,unsigned=False):
        a,b,mask,result=57,58,59,60
        def double(i):p.load(i);p.load(i);p.add();p.store(i)
        def decrement(i):p.load(i);p.push(1);p.sub();p.store(i)
        p.store(b);p.store(a)
        if op=='*':
            p.push(1);p.store(mask);p.push(0);p.store(result)
            start=p.position()
            p.load(b);p.load(mask);p.bit_and();skip=p.jump_if_zero()
            p.load(result);p.load(a);p.add();p.store(result);p.patch(skip)
            double(a);double(mask);p.load(mask);done=p.jump_if_zero()
            p.jump(start);p.patch(done);p.load(result)
            return
        # The target dialect defines large shifts rather than relying on
        # undefined C behavior: left/unsigned right yield zero; signed
        # right yields sign extension. Even a negative count is a word.
        p.load(b);p.push(0xfff0);p.bit_and();valid=p.jump_if_zero()
        if op=='>>' and not unsigned:
            p.load(a);p.push(0);p.compare('<')
        else:p.push(0)
        end=p.jump();p.patch(valid)
        if op=='<<':
            start=p.position();p.load(b);done=p.jump_if_zero()
            double(a);decrement(b);p.jump(start);p.patch(done);p.load(a)
        else:
            # Build the source mask 1<<count by doubling, then stream bits
            # into an independent destination mask starting at 1.
            p.push(1);p.store(mask)
            start=p.position();p.load(b);ready=p.jump_if_zero()
            double(mask);decrement(b);p.jump(start);p.patch(ready)
            p.push(0);p.store(result);p.push(1);p.store(b)
            start=p.position()
            p.load(a);p.load(mask);p.bit_and();skip=p.jump_if_zero()
            p.load(result);p.load(b);p.bit_or();p.store(result);p.patch(skip)
            double(mask);double(b);p.load(mask);done=p.jump_if_zero()
            p.jump(start);p.patch(done)
            if not unsigned:
                p.load(a);p.push(0);p.compare('<');positive=p.jump_if_zero()
                # Bits at and above the final destination mask are sign
                # bits. For shift 0 mask wraps to 0, so ~(0-1) is 0.
                p.load(result);p.load(b);p.push(1);p.sub();p.bit_not();p.bit_or();p.store(result)
                p.patch(positive)
            p.load(result)
        p.patch(end)
    def word_division(op,unsigned):
        """Fixed 16 rounds, no new VM opcode or system call."""
        dividend,divisor,remainder,quotient,mask,signs=55,56,57,58,59,60
        def double(i):p.load(i);p.load(i);p.add();p.store(i)
        def negate(i):p.push(0);p.load(i);p.sub();p.store(i)
        p.store(divisor);p.store(dividend)
        p.load(divisor);zero=p.jump_if_zero();ready=p.jump()
        p.patch(zero)
        # Existing VM faults transactionally on stack underflow regardless
        # of how many outer expression operands remain (at most 64).
        trap=p.position();p.drop();p.jump(trap);p.patch(ready)
        if not unsigned:
            p.push(0);p.store(signs)
            p.load(dividend);p.push(0x8000);p.bit_and();positive=p.jump_if_zero()
            negate(dividend);p.push(3);p.store(signs);p.patch(positive)
            p.load(divisor);p.push(0x8000);p.bit_and();positive=p.jump_if_zero()
            negate(divisor);p.load(signs);p.push(1);p.xor();p.store(signs);p.patch(positive)
        p.push(0);p.store(remainder);p.push(0);p.store(quotient)
        p.push(1);p.store(mask)
        start=p.position()
        # Prior remainder <= the consumed input prefix, which is at most
        # 15 bits before a round. Doubling + next bit cannot overflow.
        double(remainder);double(quotient)
        p.load(dividend);p.push(0x8000);p.bit_and();skip_bit=p.jump_if_zero()
        p.load(remainder);p.push(1);p.add();p.store(remainder);p.patch(skip_bit)
        double(dividend)
        # Flip the top bit so the VM signed comparison orders unsigned words.
        p.load(divisor);p.push(0x8000);p.xor()
        p.load(remainder);p.push(0x8000);p.xor()
        p.compare('<=');skip_sub=p.jump_if_zero()
        p.load(remainder);p.load(divisor);p.sub();p.store(remainder)
        p.load(quotient);p.push(1);p.add();p.store(quotient);p.patch(skip_sub)
        double(mask);p.load(mask);done=p.jump_if_zero();p.jump(start);p.patch(done)
        result=quotient if op=='/' else remainder
        if not unsigned:
            p.load(signs);p.push(1 if op=='/' else 2);p.bit_and();positive=p.jump_if_zero()
            negate(result);p.patch(positive)
        p.load(result)
    def array_layout(n):
        if not isinstance(n,c_ast.ArrayRef) or not isinstance(n.name,c_ast.ID) or n.name.name not in arrays:
            raise DialectError('one-dimensional declared array required')
        return arrays[n.name.name]
    def indexed_access(layout,*,write=False):
        # Stack entry: [index] for read, [value,index] for write.
        # Every successful branch consumes the index; a read pushes the
        # selected word, a write consumes the value. No scratch aliases.
        base,count=layout;done=[]
        for i in range(count):
            p.dup();p.push(i);p.compare('==');skip=p.jump_if_zero()
            p.drop()
            if write:p.store(base+i)
            else:p.load(base+i)
            done.append(p.jump());p.patch(skip)
        # No matching word (including negative or too-large index).
        # The existing interpreter discards buffered output on stack fault.
        trap=p.position();p.drop();p.jump(trap)
        for branch in done:p.patch(branch)
    def user_call(name,args,depth):
        nonlocal locals_,arrays,unsigned_locals,ended,statements,loops,return_jumps
        definition,params,_=functions[name]
        if len(args)!=len(params):raise DialectError('helper argument count mismatch')
        # Evaluate each argument exactly once, left-to-right in caller
        # scope; nested f(f(x)) is not recursive. Allocate only once
        # arguments have been emitted, then pop parameter words in reverse.
        if name in active or len(active)>=8:raise DialectError('recursive helper or maximum call depth')
        for arg in args:expr(arg,depth+1)
        if shared_calls:
            # Nested arguments may themselves call this helper; evaluate all
            # arguments before changing its shared parameter or return slots.
            if name not in shared_frames:
                base=allocate(len(params)+1)
                shared_frames[name]={'base':base,'ret':base+len(params),'calls':[]}
            frame=shared_frames[name];used.add(name)
            for i in reversed(range(len(params))):p.store(frame['base']+i)
            site=len(frame['calls'])+1
            p.push(site);p.store(frame['ret'])
            entry=p.jump();frame['calls'].append((site,entry,p.position()))
            return
        base=allocate(len(params))
        for i in reversed(range(len(params))):p.store(base+i)
        saved=(locals_,arrays,unsigned_locals,ended,statements,loops,return_jumps)
        locals_={n:base+i for i,(n,_) in enumerate(params)}
        arrays={};unsigned_locals={n for n,u in params if u}
        ended=False;statements=False;loops=[];return_jumps=[]
        active.append(name);used.add(name)
        try:
            for node in definition.body.block_items or []:statement(node)
            if not ended:raise DialectError('helper requires explicit value return on every fall-through path')
            for branch in return_jumps:p.patch(branch)
        finally:
            active.pop()
            locals_,arrays,unsigned_locals,ended,statements,loops,return_jumps=saved
    def expr(n,depth=0):
        if depth>64:raise DialectError('expression depth limit')
        if isinstance(n,c_ast.Constant):p.push(value(n))
        elif isinstance(n,c_ast.ID) and n.name in locals_:p.load(locals_[n.name])
        elif isinstance(n,c_ast.ArrayRef):
            layout=array_layout(n);expr(n.subscript,depth+1);indexed_access(layout)
        elif isinstance(n,c_ast.BinaryOp) and n.op in ('+','-','&','|','^'):
            expr(n.left,depth+1);expr(n.right,depth+1)
            {'+':p.add,'-':p.sub,'&':p.bit_and,'|':p.bit_or,'^':p.xor}[n.op]()
        elif isinstance(n,c_ast.BinaryOp) and n.op in ('*','<<','>>'):
            expr(n.left,depth+1);expr(n.right,depth+1)
            word_arithmetic(n.op,unsigned_word(n.left,depth+1))
        elif isinstance(n,c_ast.BinaryOp) and n.op in ('/','%'):
            expr(n.left,depth+1);expr(n.right,depth+1)
            word_division(n.op,unsigned_word(n.left,depth+1) or unsigned_word(n.right,depth+1))
        elif isinstance(n,c_ast.BinaryOp) and n.op in ('==','!=','<','<=','>','>='):
            comparison(n,depth);p.push(1);p.bit_and()
        elif isinstance(n,c_ast.BinaryOp) and n.op in ('&&','||'):
            # JZ consumes the left word. Both paths leave one C int
            # (0 or 1), never a VM Boolean FFFF. Still compile/check
            # every source operand even when its execution is skipped.
            expr(n.left,depth+1);zero=p.jump_if_zero()
            if n.op=='&&':
                expr(n.right,depth+1);truth_word();done=p.jump()
                p.patch(zero);p.push(0);p.patch(done)
            else:
                p.push(1);done=p.jump();p.patch(zero)
                expr(n.right,depth+1);truth_word();p.patch(done)
        elif isinstance(n,c_ast.UnaryOp) and n.op in ('+','-','~','!'):
            if n.op=='-':p.push(0)
            expr(n.expr,depth+1)
            if n.op=='-':p.sub()
            elif n.op=='~':p.bit_not()
            elif n.op=='!':p.push(0);p.compare('==');p.push(1);p.bit_and()
        elif isinstance(n,c_ast.FuncCall):
            name,args=call_parts(n)
            if name in functions:
                user_call(name,args,depth);return
            methods={'atlasos_version':p.os_version,'atlasos_abi_version':p.abi_version,'atlasos_capabilities':p.capabilities}
            if graphics and 'atlasos_graphics_draft.h' in headers:
                methods.update(atlasos_gfx_width=p.gfx_width,atlasos_gfx_height=p.gfx_height)
            if args or name not in methods:raise DialectError('unknown value intrinsic or invalid arguments')
            methods[name]()
        else:raise DialectError('unsupported expression or unknown local')
    def unsigned_word(n,depth=0):
        if depth>64:raise DialectError('expression depth limit')
        if isinstance(n,c_ast.ID):return n.name in unsigned_locals
        if isinstance(n,c_ast.ArrayRef):
            array_layout(n);return n.name.name in unsigned_locals
        if isinstance(n,c_ast.Constant):return n.type=='unsigned int'
        if isinstance(n,c_ast.BinaryOp):
            if n.op in ('==','!=','<','<=','>','>=','&&','||'):return False
            if n.op in ('<<','>>'):return unsigned_word(n.left,depth+1)
            return unsigned_word(n.left,depth+1) or unsigned_word(n.right,depth+1)
        if isinstance(n,c_ast.UnaryOp):return n.op!='!' and unsigned_word(n.expr,depth+1)
        if isinstance(n,c_ast.FuncCall):
            if isinstance(n.name,c_ast.ID) and n.name.name in functions:return functions[n.name.name][2]
            return True # typed AtlasOS word-returning intrinsic
        return False
    def truth_word():
        p.push(0);p.compare('!=');p.push(1);p.bit_and()
    def comparison(n,depth=0):
        unsigned=n.op not in ('==','!=') and (unsigned_word(n.left,depth+1) or unsigned_word(n.right,depth+1))
        expr(n.left,depth+1)
        if unsigned:p.push(0x8000);p.xor()
        expr(n.right,depth+1)
        if unsigned:p.push(0x8000);p.xor()
        p.compare(n.op)
    def condition(n):
        # Preserve the original direct comparison bytecode in statement
        # conditions. Only a comparison used as a value needs C 0/1.
        if isinstance(n,c_ast.BinaryOp) and n.op in ('==','!=','<','<=','>','>='):
            comparison(n)
        else:expr(n)
    def update(n):
        if isinstance(n,c_ast.Assignment) and n.op in ('=','+=','-=','&=','|=','^=','*=','<<=','>>=','/=','%=') and isinstance(n.lvalue,c_ast.ID) and n.lvalue.name in locals_:
            slot=locals_[n.lvalue.name]
            if n.op!='=':p.load(slot)
            expr(n.rvalue)
            if n.op in ('*=','<<=','>>='):word_arithmetic(n.op[:-1],n.lvalue.name in unsigned_locals)
            elif n.op in ('/=','%='):word_division(n.op[:-1],n.lvalue.name in unsigned_locals or unsigned_word(n.rvalue))
            elif n.op!='=':{'+=':p.add,'-=':p.sub,'&=':p.bit_and,'|=':p.bit_or,'^=':p.xor}[n.op]()
            p.store(slot)
        elif isinstance(n,c_ast.UnaryOp) and n.op in ('++','--','p++','p--') and isinstance(n.expr,c_ast.ID) and n.expr.name in locals_:
            slot=locals_[n.expr.name];p.load(slot);p.push(1)
            (p.add if '+' in n.op else p.sub)();p.store(slot)
        elif isinstance(n,c_ast.Assignment) and n.op in ('=','+=','-=','&=','|=','^=','*=','<<=','>>=','/=','%=') and isinstance(n.lvalue,c_ast.ArrayRef):
            layout=array_layout(n.lvalue);unsigned=n.lvalue.name.name in unsigned_locals
            expr(n.lvalue.subscript)
            if n.op!='=':p.dup();indexed_access(layout)
            expr(n.rvalue)
            if n.op in ('*=','<<=','>>='):word_arithmetic(n.op[:-1],unsigned)
            elif n.op in ('/=','%='):word_division(n.op[:-1],unsigned or unsigned_word(n.rvalue))
            elif n.op!='=':{'+=':p.add,'-=':p.sub,'&=':p.bit_and,'|=':p.bit_or,'^=':p.xor}[n.op]()
            p.swap();indexed_access(layout,write=True)
        elif isinstance(n,c_ast.UnaryOp) and n.op in ('++','--','p++','p--') and isinstance(n.expr,c_ast.ArrayRef):
            layout=array_layout(n.expr);expr(n.expr.subscript)
            p.dup();indexed_access(layout);p.push(1)
            (p.add if '+' in n.op else p.sub)();p.swap();indexed_access(layout,write=True)
        else:raise DialectError('only local assignment or stand-alone increment/decrement supported')
    def loop_body(body,depth):
        frame=([],[]);loops.append(frame)
        try:control_body(body,depth+1)
        finally:loops.pop()
        return frame
    def literal_text(n):
        if not isinstance(n,c_ast.Constant) or n.type!='string' or not n.value.startswith('"') or not n.value.endswith('"'):
            raise DialectError('explicit ASCII string literal required')
        raw=n.value[1:-1];out=[];i=0
        while i<len(raw):
            char=raw[i];i+=1
            if char=='\\':
                if i==len(raw) or raw[i] not in _ESCAPES:raise DialectError('unsupported string escape')
                char=chr(_ESCAPES[raw[i]]);i+=1
            # No implicit C string storage or terminator; only console bytes.
            if char!='\n' and not 32<=ord(char)<=126:raise DialectError('printable ASCII or LF required')
            out.append(char)
        return ''.join(out)
    def control_body(n,depth):
        if not isinstance(n,c_ast.Compound):raise DialectError('explicit braces required for control blocks')
        for s in n.block_items or []:statement(s,depth)
    def statement(n,depth=0):
        nonlocal ended,statements,next_slot
        if depth>32:raise DialectError('control nesting limit')
        if ended:raise DialectError('no statement after return')
        if isinstance(n,c_ast.Decl):
            if (depth or statements or n.name is None or n.name in locals_ or n.name in arrays or n.name.startswith('_') or n.name.startswith('atlasos_') or
                n.name=='main' or n.name in functions or not n.name.isascii() or n.init is None or n.quals or n.storage or n.funcspec or n.bitsize or n.align):
                raise DialectError('initialized local declarations before statements only')
            array=isinstance(n.type,c_ast.ArrayDecl)
            t=n.type.type if array else n.type
            if (not isinstance(t,c_ast.TypeDecl) or t.quals or not isinstance(t.type,c_ast.IdentifierType) or tuple(t.type.names) not in _TYPES):
                raise DialectError('initialized 16-bit scalar or one-dimensional array required')
            count=1
            if array:
                dim=n.type.dim
                if n.type.dim_quals or not isinstance(dim,c_ast.Constant) or dim.type not in ('int','unsigned int'):
                    raise DialectError('array size must be a literal 1..16')
                count=value(dim)
                if not 1<=count<=16 or not isinstance(n.init,c_ast.InitList) or len(n.init.exprs)>count:
                    raise DialectError('array size 1..16 with brace initializer required')
            # Reserve the declaration's own contiguous span before any
            # nested helper initializer allocates its independent slots.
            base=allocate(count)
            if array:
                for i in range(count):
                    if i<len(n.init.exprs):expr(n.init.exprs[i])
                    else:p.push(0)
                    p.store(base+i)
                arrays[n.name]=(base,count)
            else:
                expr(n.init);locals_[n.name]=base;p.store(base)
            if 'unsigned' in t.type.names or 'uint16_t' in t.type.names:unsigned_locals.add(n.name)
        elif isinstance(n,c_ast.If):
            statements=True;condition(n.cond);skip=p.jump_if_zero()
            control_body(n.iftrue,depth+1)
            true_returns=ended
            ended=False
            if n.iffalse is not None:
                # The returned arm cannot fall through. Avoid emitting
                # an unnecessary jump (including one past the final HALT).
                done=None if true_returns else p.jump()
                p.patch(skip)
                control_body(n.iffalse,depth+1)
                ended=true_returns and ended
                if done is not None:p.patch(done)
            else:p.patch(skip)
        elif isinstance(n,c_ast.While):
            statements=True;start=p.position();condition(n.cond);done=p.jump_if_zero()
            breaks,continues=loop_body(n.stmt,depth)
            ended=False # a loop may not execute, or may break
            for pos in continues:p.patch(pos,start)
            p.jump(start);p.patch(done)
            for pos in breaks:p.patch(pos)
        elif isinstance(n,c_ast.For):
            statements=True
            if n.init is not None:update(n.init)
            start=p.position()
            if n.cond is None:p.push(1)
            else:condition(n.cond)
            done=p.jump_if_zero()
            breaks,continues=loop_body(n.stmt,depth)
            ended=False # a loop may not execute, or may break
            step=p.position()
            for pos in continues:p.patch(pos,step)
            if n.next is not None:update(n.next)
            p.jump(start);p.patch(done)
            for pos in breaks:p.patch(pos)
        elif isinstance(n,(c_ast.Break,c_ast.Continue)):
            if not loops:raise DialectError('break/continue require enclosing loop')
            statements=True;loops[-1][0 if isinstance(n,c_ast.Break) else 1].append(p.jump())
        elif isinstance(n,(c_ast.Assignment,c_ast.UnaryOp)):
            statements=True;update(n)
        elif isinstance(n,c_ast.FuncCall):
            statements=True;name,args=call_parts(n)
            if name in functions:
                user_call(name,args,0);p.drop();return
            methods={'atlasos_putc':(1,p.console_putc),'atlasos_print_int':(1,p.console_print_word),'atlasos_print_word':(1,lambda:p.console_print_word(signed=False))}
            if graphics and 'atlasos_graphics_draft.h' in headers:
                methods.update(atlasos_gfx_clear=(1,p.gfx_clear),atlasos_fill_rect=(5,p.fill_rect),atlasos_present=(0,p.present))
            if name=='atlasos_print_text':
                if len(args)!=1:raise DialectError('print_text requires exactly one literal')
                p.console_write(literal_text(args[0]))
            else:
                if name not in methods or len(args)!=methods[name][0]:raise DialectError('unknown void intrinsic or invalid arguments')
                for a in args:expr(a)
                methods[name][1]()
        elif isinstance(n,c_ast.Return) and n.expr is not None:
            statements=True;expr(n.expr)
            # Every return leaves one word. Nested early returns branch
            # to the current expansion's join, never an enclosing join.
            # A final top-level return falls through without extra code.
            if depth:return_jumps.append(p.jump())
            ended=True
        else:raise DialectError('unsupported C statement')
    for node in main.body.block_items or []:statement(node)
    if not ended:raise DialectError('explicit value return on every fall-through path required')
    for branch in return_jumps:p.patch(branch)
    if shared_calls and shared_frames:
        # Main returns one value, then skips the shared bodies and their
        # dispatchers. Lower discovered helpers once, including new callees.
        main_done=p.jump()
        while any('entry' not in frame for frame in shared_frames.values()):
            name,frame=next((n,f) for n,f in shared_frames.items() if 'entry' not in f)
            definition,params,_=functions[name]
            frame['entry']=p.position()
            locals_={n:frame['base']+i for i,(n,_) in enumerate(params)}
            arrays={};unsigned_locals={n for n,u in params if u}
            ended=False;statements=False;loops=[];return_jumps=[]
            active.append(name)
            try:
                for node in definition.body.block_items or []:statement(node)
                if not ended:raise DialectError('helper requires explicit value return on every fall-through path')
                for branch in return_jumps:p.patch(branch)
                frame['returned']=p.jump()
            finally:active.pop()
        # A helper may gain further callers while later bodies are lowered.
        # Only now are all entry fixups and the finite return tables known.
        for frame in shared_frames.values():
            for _,entry,_ in frame['calls']:p.patch(entry,frame['entry'])
            p.patch(frame['returned'])
            for site,_,continuation in frame['calls']:
                if fast_shared_calls:
                    # 16-bit subtraction is zero iff the complete token
                    # matches. JZ consumes only that difference; the return
                    # value below it remains untouched. Target is constant.
                    p.load(frame['ret']);p.push(site);p.sub()
                    p.jump_if_zero(continuation)
                else:
                    p.load(frame['ret']);p.push(site);p.compare('==')
                    other=p.jump_if_zero();p.jump(continuation);p.patch(other)
            # Invalid return identity fails the existing transactional stack
            # contract instead of executing an arbitrary target.
            trap=p.position();p.drop();p.jump(trap)
        p.patch(main_done)
    p.halt()
    if used!=set(functions):raise DialectError('all helper definitions must be reachable from main')
    return p.to_bytes()

def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('source',type=Path);cli.add_argument('output',type=Path)
    cli.add_argument('--graphics-reference',action='store_true',help='emit experimental SYS5..9')
    calls=cli.add_mutually_exclusive_group()
    calls.add_argument('--shared-calls',action='store_true',help='use bounded shared helper bodies (C09 legacy dispatcher)')
    calls.add_argument('--fast-shared-calls',action='store_true',help='use shared bodies and direct checked return branches')
    args=cli.parse_args()
    try:
        with args.source.open('rb') as f:raw=f.read(16385)
        if len(raw)>16384:raise DialectError('source too large')
        code=compile_source(raw.decode('utf-8'),graphics=args.graphics_reference,shared_calls=args.shared_calls,fast_shared_calls=args.fast_shared_calls)
        with args.output.open('xb') as f:f.write(code)
        print(f'Atlas C: {(len(code)-16)//4} instructions -> {args.output.name}')
    except (ValueError,OSError) as e:
        print(f'Atlas C: {e}',file=sys.stderr);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
