"""Original 16x16 arrow and fixed-address cursor upload (logical words)."""
from pathlib import Path
from itertools import groupby
ROOT=Path(__file__).resolve().parents[1]
# Magenta transparent, black outline, white body. No copyrighted glyph.
ARROW=(
 '#...............',
 '##..............',
 '#O#.............',
 '#OO#............',
 '#OOO#...........',
 '#OOOO#..........',
 '#OOOOO#.........',
 '#OOOOOO#........',
 '#OOOOOOO#.......',
 '#OOOOOOOO#......',
 '#OOOO#####......',
 '#OO#O#..........',
 '#O#.#O#.........',
 '##..#O#.........',
 '#....#O#........',
 '.....###........',
)
def cursor_words():
    assert len(ARROW)==16 and all(len(row)==16 for row in ARROW)
    color={'.':0xe3,'#':0,'O':0xff}
    return [(color[row[x]]<<8)|color[row[x+1]] for row in ARROW for x in range(0,16,2)]
def cursor_asm(*,compact=False):
    code=[(ROOT/'Software/os/desktop_cursor.asm').read_text()]
    if compact:
        # Fixed, contiguous runs. During initialization visibility is off.
        # Previous x/y (14089/90) are unobserved until next successful move;
        # shared shape continuation 14093 is free after the serialized draw.
        code += ['@28672','D=A','@14089','M=D']
        # There are just seven distinct packed pixel pairs; share their
        # constant-loading stubs. Keep the original run order and exact
        # write/readback/fail-stop behavior, not a bulk overwrite.
        colors={w:i for i,w in enumerate(sorted(set(cursor_words())))}
        for i,(w,group) in enumerate(groupby(cursor_words())):
            n=len(list(group));ret=f'GFX_CURSOR_RUN_DONE_{i}'
            code += ['@14090','M=1'] if n==1 else [f'@{n}','D=A','@14090','M=D']
            code += [f'@{ret}','D=A','@14093','M=D',f'@GFX_CURSOR_COLOR_{colors[w]}','0;JMP',f'({ret})']
        code += ['@GFX_CURSOR_TILE_DONE','0;JMP']
        for w,i in colors.items():
            code += [f'(GFX_CURSOR_COLOR_{i})']
            if w in (0,65535):code += ['@14086','M=0' if w==0 else 'M=-1']
            else:code += ([f'@{w}','D=A'] if w<32768 else [f'@{65535-w}','D=!A'])+['@14086','M=D']
            code += ['@GFX_CURSOR_RUN','0;JMP']
        code += ['(GFX_CURSOR_RUN)',
            '@14086','D=M','@14089','A=M','M=D','D=M','@14086','D=D-M',
            '@GFX_CURSOR_TILE_FAILED','D;JNE','@14089','M=M+1',
            '@14090','MD=M-1','@GFX_CURSOR_RUN','D;JGT',
            '@14093','A=M','0;JMP','(GFX_CURSOR_TILE_DONE)']
    else:
        for i,w in enumerate(cursor_words()):
            code+=([f'@{w}','D=A'] if w<32768 else [f'@{65535-w}','D=!A'])
            code += ['@14086','M=D',f'@{0x7000+i}','M=D','D=M','@14086','D=D-M','@GFX_CURSOR_TILE_FAILED','D;JNE']
    code += ['@14088','M=1','@14092','M=0','(GFX_CURSOR_TILE_FAILED)','@14085','D=M','@BANK_CTRL','M=D','@GFX_CURSOR_RETURN','0;JMP']
    code += ['''(GFX_CURSOR_UPDATE)
@14088
D=M
@GFX_CURSOR_RETURN
D;JEQ
@14078
D=M
@GFX_CURSOR_HIDE
D;JEQ
@14091
D=M
@GFX_CURSOR_MOVE
D;JEQ
@14076
D=M
@14089
D=D-M
@GFX_CURSOR_MOVE
D;JNE
@14077
D=M
@14090
D=D-M
@GFX_CURSOR_RETURN
D;JEQ
(GFX_CURSOR_MOVE)
@14076
D=M
@14089
M=D
@SPRITE_0_X
M=D
@14077
D=M
@14090
M=D
@SPRITE_0_Y
M=D
@SPRITE_0_FLAGS
M=1
@14091
M=1
@GFX_CURSOR_PUBLISH
0;JMP
(GFX_CURSOR_HIDE)
@14088
D=M
@GFX_CURSOR_RETURN
D;JEQ
@14091
D=M
@GFX_CURSOR_RETURN
D;JEQ
@14091
M=0
@SPRITE_0_FLAGS
M=0
(GFX_CURSOR_PUBLISH)
@16361
D=!A
@SPRITE_0_COMMIT
M=D
(GFX_CURSOR_RETURN)
@14087
A=M
0;JMP''']
    return '\n'.join(code)+'\n'
if __name__=='__main__':print(cursor_asm(),end='')
