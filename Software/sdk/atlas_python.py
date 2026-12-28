#!/usr/bin/env python3
"""AtlasPython 0.2: deliberately small static dialect -> ATX2 bytecode.

Uses Python's AST parser as a convenience, never eval/exec or import code
from the program. Compilation runs on a modern host; execution is native
AtlasOS ATX2. Integer values are unsigned 16-bit words, arithmetic wraps.
"""
import argparse, ast, sys
from pathlib import Path
from atlas_os_api import AtlasProgram

class DialectError(ValueError):pass

def compile_source(source, *, graphics=False):
    if not isinstance(source,str) or len(source.encode('utf-8'))>16384:
        raise DialectError('source too large or not text')
    try:tree=ast.parse(source,mode='exec')
    except (SyntaxError,ValueError,RecursionError) as e:raise DialectError('invalid AtlasPython syntax') from e
    if sum(1 for _ in ast.walk(tree))>4096:raise DialectError('source complexity limit')
    p=AtlasProgram(graphics=graphics);local={};imported=False;ended=False
    def expr(n,depth=0):
        if depth>64:raise DialectError('expression depth limit')
        if isinstance(n,ast.Constant) and type(n.value) is int:p.push(n.value)
        elif isinstance(n,ast.Name) and n.id in local:p.load(local[n.id])
        elif isinstance(n,ast.BinOp) and isinstance(n.op,(ast.Add,ast.Sub)):
            expr(n.left,depth+1);expr(n.right,depth+1)
            if isinstance(n.op,ast.Add):p.add()
            else:p.sub()
        elif isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.USub):
            p.push(0);expr(n.operand,depth+1);p.sub()
        elif (imported and isinstance(n,ast.Call) and not n.args and not n.keywords and
              isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name) and n.func.value.id=='atlasos'):
            methods={'version':p.os_version,'abi_version':p.abi_version,'capabilities':p.capabilities}
            if graphics:methods.update(gfx_width=p.gfx_width,gfx_height=p.gfx_height)
            if n.func.attr not in methods:raise DialectError('unknown OS service')
            methods[n.func.attr]()
        else:raise DialectError('unsupported expression or unknown variable')
    def condition(n):
        if isinstance(n,ast.Compare):
            ops={ast.Eq:"==",ast.NotEq:"!=",ast.Lt:"<",ast.LtE:"<=",ast.Gt:">",ast.GtE:">="}
            if len(n.ops)!=1 or len(n.comparators)!=1 or type(n.ops[0]) not in ops:
                raise DialectError('one word comparison required')
            expr(n.left);expr(n.comparators[0]);p.compare(ops[type(n.ops[0])])
        else:expr(n)
    def statement(s,depth=0):
        nonlocal imported,ended
        if depth>32:raise DialectError('control nesting limit')
        if ended:raise DialectError('no statements after exit')
        if isinstance(s,ast.Import):
            if depth or imported or len(s.names)!=1 or s.names[0].name!='atlasos' or s.names[0].asname:
                raise DialectError('only import atlasos is supported once')
            imported=True
        elif isinstance(s,ast.If):
            condition(s.test);skip=p.jump_if_zero()
            for nested in s.body:statement(nested,depth+1)
            if s.orelse:
                done=p.jump();p.patch(skip)
                for nested in s.orelse:statement(nested,depth+1)
                p.patch(done)
            else:p.patch(skip)
        elif isinstance(s,ast.While):
            if s.orelse:raise DialectError('while-else is unsupported')
            start=p.position();condition(s.test);done=p.jump_if_zero()
            for nested in s.body:statement(nested,depth+1)
            p.jump(start);p.patch(done)
        elif isinstance(s,ast.Assign) and len(s.targets)==1 and isinstance(s.targets[0],ast.Name):
            name=s.targets[0].id
            if name in ('atlasos','print','exit') or name.startswith('_') or not name.isascii():
                raise DialectError('reserved or unsupported variable name')
            expr(s.value)
            if name not in local:
                if depth:raise DialectError('initialize variables before control blocks')
                if len(local)==64:raise DialectError('local variable capacity')
                local[name]=len(local)
            p.store(local[name])
        elif (imported and isinstance(s,ast.Expr) and isinstance(s.value,ast.Call)
              and isinstance(s.value.func,ast.Attribute) and isinstance(s.value.func.value,ast.Name)
              and s.value.func.value.id=='atlasos' and not s.value.keywords):
            call=s.value
            methods={'putc':(1,p.console_putc),'print_u16':(1,lambda:p.console_print_word(signed=False))}
            if graphics:methods.update(gfx_clear=(1,p.gfx_clear),fill_rect=(5,p.fill_rect),present=(0,p.present))
            if call.func.attr not in methods:raise DialectError('unknown OS statement')
            n,method=methods[call.func.attr]
            if len(call.args)!=n:raise DialectError('wrong graphics argument count')
            for arg in call.args:expr(arg)
            method()
        elif (isinstance(s,ast.Expr) and isinstance(s.value,ast.Call) and
              isinstance(s.value.func,ast.Name) and len(s.value.args)==1 and not s.value.keywords):
            call=s.value
            if call.func.id=='print':
                if isinstance(call.args[0],ast.Constant) and isinstance(call.args[0].value,str):p.console_write(call.args[0].value+'\n')
                else:expr(call.args[0]);p.console_print_word()
            elif call.func.id=='exit':
                if depth:raise DialectError('exit is only allowed at top level')
                expr(call.args[0]);p.halt();ended=True
            else:raise DialectError('only print(literal or word) or exit(word) are statements')
        else:raise DialectError('unsupported statement')
    for s in tree.body:statement(s)
    if not ended:p.push(0);p.halt()
    return p.to_bytes()

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path);parser.add_argument('output',type=Path);parser.add_argument('--graphics-reference',action='store_true',help='emit draft SYS 5..9; requires future graphics ROM');args=parser.parse_args()
    try:
        # Bounded ordinary source read; explicit new output, no overwrite.
        with args.source.open('rb') as f:raw=f.read(16385)
        if len(raw)>16384:raise DialectError('source too large')
        data=compile_source(raw.decode('utf-8'),graphics=args.graphics_reference)
        with args.output.open('xb') as f:f.write(data)
        print(f'AtlasPython: {(len(data)-16)//4} instructions -> {args.output.name}')
    except (ValueError,OSError) as exc:print(f'AtlasPython: {exc}',file=sys.stderr);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
