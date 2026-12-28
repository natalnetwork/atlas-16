"""Generate native guest hit-test code from the drawn half-open geometry."""
from pathlib import Path
from atlas_desktop_layout import HIT_REGIONS
ROOT=Path(__file__).resolve().parents[1]
def input_asm():
    parts=[(ROOT/'Software/os/desktop_pointer_state.asm').read_text()]
    for i,(_,x,y,w,h) in enumerate(HIT_REGIONS,1):
        next_label=f'DESKTOP_HIT_NEXT_{i}'
        parts.append(f'''
@14076
D=M
@{x}
D=D-A
@{next_label}
D;JLT
@14076
D=M
@{x+w}
D=D-A
@{next_label}
D;JGE
@14077
D=M
@{y}
D=D-A
@{next_label}
D;JLT
@14077
D=M
@{y+h}
D=D-A
@{next_label}
D;JGE
@{i}
D=A
@14079
M=D
@14081
A=M
0;JMP
({next_label})''')
    parts.append('@14079\nM=0\n@14081\nA=M\n0;JMP\n')
    return '\n'.join(parts)
if __name__=='__main__':print(input_asm(),end='')
