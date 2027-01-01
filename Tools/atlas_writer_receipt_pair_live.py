"""Opt-in synthetic pre-draw receipt pair reader. No reuse/draw authority."""
import re
from pathlib import Path
from hackasm import strip_line
from atlas_dos_metadata import check_ne,branch_equal,label,jump,clear,move,replace_once
from atlas_modal_alert_link import nonzero,put
from atlas_native_writer_gate import OWN,MODE,TRAP
from atlas_dos_snapshot_integration import EVENT
from atlas_writer_marker_live import MARKER,QUEUE,PRE,token,witness,clear_valid
BASE='92f79f3c8c9e27a5cf93ee6519a615ac83eb146cd33a8f1eca87539408549deb'
ROOT=Path(__file__).resolve().parents[1]
P=5650;END=5799;PTR=6010;RET=6009
FIX=(6006,6007,6008);MAGIC=0x5b23
BAD='WR_PAIR_QUERY_DENY'
RESUME='WR_PAIR_PRE_RESUME'
def relocate():
    out=[];touched=set()
    for line in (ROOT/'Software/os/graphics_writer_receipt_pair_read.asm').read_text().splitlines():
        v=strip_line(line)
        if (ma:=re.fullmatch(r'@(\d+)',v)) and 12600<=int(ma[1])<=12749:
            a=int(ma[1]);touched.add(a);line=f'@{a-12600+P}'
        out.append(line)
    if not touched:raise ValueError('reader scratch missing')
    return '\n'.join(out)+'\n'
def transform(m):
    # The existing page2 marker gate already owns this isolated phase;
    # normal PRE still invalidates target and renders the whole frame.
    m=replace_once(m,label('WR_MARKER_DO_PRE'),label('WR_MARKER_DO_PRE')+jump('WR_PAIR_PRE_ENTRY')+label(RESUME))
    s=label('WR_PAIR_PRE_ENTRY')+token()+witness()+check_ne(EVENT,PRE,TRAP)+clear(*FIX,PTR,RET)
    s+=check_ne(MARKER+6,3,'WR_PAIR_NO_READ')+check_ne(MARKER+12,0,'WR_PAIR_NO_READ')+nonzero(QUEUE,'WR_PAIR_NO_READ')
    s+=branch_equal(MARKER+1,OWN,'WR_PAIR_NO_READ')+branch_equal(MARKER+2,OWN,'WR_PAIR_NO_READ')+check_ne(MARKER+3,1,'WR_PAIR_NO_READ')+branch_equal(MARKER+15,3001,'WR_PAIR_NO_READ')+branch_equal(MARKER+11,MODE,'WR_PAIR_NO_READ')
    s+=label('WR_PAIR_QUERY_FIXTURE')+check_ne(FIX[0],MAGIC,'WR_PAIR_NO_READ')+f'@{FIX[1]}\nD=!M\n@{MAGIC}\nD=D-A\n@WR_PAIR_NO_READ\nD;JNE\n'+branch_equal(FIX[2],OWN,'WR_PAIR_NO_READ')+clear(*FIX)
    # Canonical old marker is the existing native PRE snapshot.
    s+='@WR_PAIR_MARKER_CHECKED\nD=A\n@5500\nM=D\n'+jump('WR_MARKER_VALIDATE')
    s+=label('WR_PAIR_MARKER_CHECKED')+token()+witness()+check_ne(5517,0,BAD)
    s+=move([OWN,MARKER+2,MARKER+3,MODE],[P+1,P+2,P+3,P+8])+put(P+9,1)
    s+=f'@{MODE}\nD=M\n@WR_PAIR_FRONT_B\nD;JNE\n'
    s+=branch_equal(MARKER+4,MARKER+7,BAD)+branch_equal(MARKER+5,MARKER+8,BAD)+move([MARKER+9,MARKER+10,MARKER+7,MARKER+8],range(P+4,P+8))+jump('WR_PAIR_CALL')
    s+=label('WR_PAIR_FRONT_B')+check_ne(MODE,1,BAD)+branch_equal(MARKER+4,MARKER+9,BAD)+branch_equal(MARKER+5,MARKER+10,BAD)+move([MARKER+7,MARKER+8,MARKER+9,MARKER+10],range(P+4,P+8))
    s+=label('WR_PAIR_CALL')+f'@WR_PAIR_READER_DONE\nD=A\n@{P}\nM=D\n'+jump('WR_PAIR_READ')
    s+=label('WR_PAIR_READER_DONE')+token()+witness()+label('WR_PAIR_QUERY_OBSERVED')
    s+=f'@{P+10}\nD=M\n@WR_PAIR_CLEAN_CONTINUE\nD;JEQ\n@4\nD=D-A\n@WR_PAIR_CLEAN_TRAP\nD;JEQ\n'
    # Definite malformed/unsafe pair must not leave the previous surface
    # marked valid. Full draw proceeds, and any later verified commit
    # may establish just the newly rendered target.
    s+=label(BAD)+clear_valid()+move(range(MARKER,MARKER+16),range(5501,5517))
    s+=label('WR_PAIR_CLEAN_CONTINUE')+'@WR_PAIR_QUERY_SCRUBBED\nD=A\n'+jump('WR_PAIR_CLEAN')
    s+=label('WR_PAIR_CLEAN_TRAP')+'@'+TRAP+'\nD=A\n'
    s+=label('WR_PAIR_CLEAN')+f'@{RET}\nM=D\n'+put(PTR,P)+label('WR_PAIR_ZERO_TEMP')+f'@{PTR}\nA=M\nM=0\n@{PTR}\nMD=M+1\n@{END+1}\nD=D-A\n@WR_PAIR_ZERO_TEMP\nD;JLT\n'
    s+=put(PTR,P)+label('WR_PAIR_VERIFY_TEMP')+f'@{PTR}\nA=M\nD=M\n@{TRAP}\nD;JNE\n@{PTR}\nMD=M+1\n@{END+1}\nD=D-A\n@WR_PAIR_VERIFY_TEMP\nD;JLT\n'
    s+=clear(PTR,*FIX)+f'@{RET}\nD=M\nM=0\nA=D\n0;JMP\n'+label('WR_PAIR_QUERY_SCRUBBED')+jump(RESUME)
    s+=label('WR_PAIR_NO_READ')+clear(*FIX,PTR,RET)+jump(RESUME)
    return m+s+relocate()
