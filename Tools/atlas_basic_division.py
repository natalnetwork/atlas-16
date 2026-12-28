"""Opt-in native BASIC signed division extension, stable SDK unchanged."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def enable_division(source):
    edits=[
        ("// 5 stack capacity. Arithmetic wraps modulo 65536.","// 5 stack capacity, 8 divide by zero. Arithmetic wraps modulo 65536."),
        ("@42\nD=D-A\n@BE_BINARY\nD;JEQ\n@4287","@42\nD=D-A\n@BE_BINARY\nD;JEQ\n@4287\nD=M\n@47\nD=D-A\n@BE_BINARY\nD;JEQ\n@4287"),
        ("@42\nD=D-A\n@BE_DO_REDUCE\nD;JNE\n// Incoming * waits behind lower precedence +/-. Unary and * reduce.","@42\nD=D-A\n@BE_MUL_PREC\nD;JEQ\n@5\nD=D-A\n@BE_DO_REDUCE\nD;JNE\n(BE_MUL_PREC)\n// Incoming * or / waits behind lower +/-. Unary, * and / reduce."),
        ("@42\nD=D-A\n@BE_SYNTAX\nD;JNE\n// 16 rounds","@42\nD=D-A\n@BE_MULTIPLY\nD;JEQ\n@5\nD=D-A\n@BE_DIVIDE\nD;JEQ\n@BE_SYNTAX\n0;JMP\n(BE_MULTIPLY)\n// 16 rounds"),
        ("(BE_ADD)\n",(ROOT/"Software/os/native_basic_divide.asm").read_text()+"(BE_ADD)\n"),
    ]
    for before,after in edits:
        assert source.count(before)==1,("BASIC division anchor",before)
        source=source.replace(before,after,1)
    return source
