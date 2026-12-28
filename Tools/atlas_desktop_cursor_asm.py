"""Original 16x16 arrow and fixed-address cursor upload (logical words)."""
from pathlib import Path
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
def cursor_asm():
    code=[(ROOT/'Software/os/desktop_cursor.asm').read_text()]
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
