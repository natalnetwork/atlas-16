#!/usr/bin/env python3
"""Atlas C 0.2: bounded C syntax cross-compiler, not full ANSI C.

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

def compile_source(source,*,graphics=False):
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
    work=[tree];count=0
    while work:
        n=work.pop();count+=1
        if count>4096:raise DialectError('source complexity limit')
        work.extend(child for _,child in n.children())
    if len(tree.ext)!=3 or not isinstance(tree.ext[2],c_ast.FuncDef):
        raise DialectError('exactly one int main(void) required')
    main=tree.ext[2];fn=main.decl.type
    if (main.decl.name!='main' or main.decl.storage or main.decl.quals or main.decl.funcspec or main.decl.align or
        not isinstance(fn,c_ast.FuncDecl) or not isinstance(fn.type,c_ast.TypeDecl) or
        fn.type.quals or not isinstance(fn.type.type,c_ast.IdentifierType) or fn.type.type.names!=['int'] or
        not isinstance(fn.args,c_ast.ParamList) or len(fn.args.params)!=1):
        raise DialectError('exactly int main(void) required')
    param=fn.args.params[0]
    if (not isinstance(param,c_ast.Typename) or not isinstance(param.type,c_ast.TypeDecl) or
        not isinstance(param.type.type,c_ast.IdentifierType) or param.type.type.names!=['void'] or param.quals or main.param_decls):
        raise DialectError('main takes no arguments')
    p=AtlasProgram(graphics=graphics);locals_={};unsigned_locals=set();ended=False;statements=False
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
        if not headers:raise DialectError('include AtlasOS contract first')
        args=[] if n.args is None else n.args.exprs
        return n.name.name,args
    def expr(n,depth=0):
        if depth>64:raise DialectError('expression depth limit')
        if isinstance(n,c_ast.Constant):p.push(value(n))
        elif isinstance(n,c_ast.ID) and n.name in locals_:p.load(locals_[n.name])
        elif isinstance(n,c_ast.BinaryOp) and n.op in ('+','-'):
            expr(n.left,depth+1);expr(n.right,depth+1)
            (p.add if n.op=='+' else p.sub)()
        elif isinstance(n,c_ast.UnaryOp) and n.op in ('+','-'):
            if n.op=='-':p.push(0)
            expr(n.expr,depth+1)
            if n.op=='-':p.sub()
        elif isinstance(n,c_ast.FuncCall):
            name,args=call_parts(n)
            methods={'atlasos_version':p.os_version,'atlasos_abi_version':p.abi_version,'atlasos_capabilities':p.capabilities}
            if graphics and 'atlasos_graphics_draft.h' in headers:
                methods.update(atlasos_gfx_width=p.gfx_width,atlasos_gfx_height=p.gfx_height)
            if args or name not in methods:raise DialectError('unknown value intrinsic or invalid arguments')
            methods[name]()
        else:raise DialectError('unsupported expression or unknown local')
    def unsigned_word(n,depth=0):
        if depth>64:raise DialectError('expression depth limit')
        if isinstance(n,c_ast.ID):return n.name in unsigned_locals
        if isinstance(n,c_ast.Constant):return n.type=='unsigned int'
        if isinstance(n,c_ast.BinaryOp):return unsigned_word(n.left,depth+1) or unsigned_word(n.right,depth+1)
        if isinstance(n,c_ast.UnaryOp):return unsigned_word(n.expr,depth+1)
        if isinstance(n,c_ast.FuncCall):return True # typed AtlasOS word-returning intrinsic
        return False
    def condition(n):
        if isinstance(n,c_ast.BinaryOp) and n.op in ('==','!=','<','<=','>','>='):
            unsigned=n.op not in ('==','!=') and (unsigned_word(n.left) or unsigned_word(n.right))
            expr(n.left)
            if unsigned:p.push(0x8000);p.xor()
            expr(n.right)
            if unsigned:p.push(0x8000);p.xor()
            p.compare(n.op)
        else:expr(n)
    def control_body(n,depth):
        if not isinstance(n,c_ast.Compound):raise DialectError('explicit braces required for control blocks')
        for s in n.block_items or []:statement(s,depth)
    def statement(n,depth=0):
        nonlocal ended,statements
        if depth>32:raise DialectError('control nesting limit')
        if ended:raise DialectError('no statement after return')
        if isinstance(n,c_ast.Decl):
            if (depth or statements or n.name is None or n.name in locals_ or n.name.startswith('_') or n.name.startswith('atlasos_') or
                n.name=='main' or not n.name.isascii() or n.init is None or n.quals or n.storage or n.funcspec or n.bitsize or n.align or
                not isinstance(n.type,c_ast.TypeDecl) or n.type.quals or not isinstance(n.type.type,c_ast.IdentifierType) or
                tuple(n.type.type.names) not in _TYPES or len(locals_)>=64):
                raise DialectError('initialized scalar declarations before statements only')
            expr(n.init);locals_[n.name]=len(locals_);p.store(locals_[n.name])
            if 'unsigned' in n.type.type.names or 'uint16_t' in n.type.type.names:unsigned_locals.add(n.name)
        elif isinstance(n,c_ast.If):
            statements=True;condition(n.cond);skip=p.jump_if_zero()
            control_body(n.iftrue,depth+1)
            if n.iffalse is not None:
                done=p.jump();p.patch(skip)
                control_body(n.iffalse,depth+1);p.patch(done)
            else:p.patch(skip)
        elif isinstance(n,c_ast.While):
            statements=True;start=p.position();condition(n.cond);done=p.jump_if_zero()
            control_body(n.stmt,depth+1);p.jump(start);p.patch(done)
        elif isinstance(n,c_ast.Assignment) and n.op=='=' and isinstance(n.lvalue,c_ast.ID) and n.lvalue.name in locals_:
            statements=True;expr(n.rvalue);p.store(locals_[n.lvalue.name])
        elif isinstance(n,c_ast.FuncCall):
            statements=True;name,args=call_parts(n);methods={'atlasos_putc':(1,p.console_putc),'atlasos_print_int':(1,p.console_print_word),'atlasos_print_word':(1,lambda:p.console_print_word(signed=False))}
            if graphics and 'atlasos_graphics_draft.h' in headers:
                methods.update(atlasos_gfx_clear=(1,p.gfx_clear),atlasos_fill_rect=(5,p.fill_rect),atlasos_present=(0,p.present))
            if name not in methods or len(args)!=methods[name][0]:raise DialectError('unknown void intrinsic or invalid arguments')
            for a in args:expr(a)
            methods[name][1]()
        elif isinstance(n,c_ast.Return) and n.expr is not None:
            if depth:raise DialectError('return is only allowed at top level')
            statements=True;expr(n.expr);p.halt();ended=True
        else:raise DialectError('unsupported C statement')
    for node in main.body.block_items or []:statement(node)
    if not ended:raise DialectError('explicit final return required')
    return p.to_bytes()

def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('source',type=Path);cli.add_argument('output',type=Path)
    cli.add_argument('--graphics-reference',action='store_true',help='emit experimental SYS5..9')
    args=cli.parse_args()
    try:
        with args.source.open('rb') as f:raw=f.read(16385)
        if len(raw)>16384:raise DialectError('source too large')
        code=compile_source(raw.decode('utf-8'),graphics=args.graphics_reference)
        with args.output.open('xb') as f:f.write(code)
        print(f'Atlas C: {(len(code)-16)//4} instructions -> {args.output.name}')
    except (ValueError,OSError) as e:
        print(f'Atlas C: {e}',file=sys.stderr);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
