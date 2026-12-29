"""Actual CPU and delayed protected bank window for frame comparator."""
import tempfile,subprocess,shutil
from pathlib import Path
from test_atlas_gui_frame_compare import ROOT,CANDIDATE,fixtures,expected,first_pass,second_pass

def read_trace(a,b):
    trace=[]
    def single(bank,offset):
        trace.append((bank<<12)|offset)
    def span(offsets):
        for o in offsets:
            single(210,o);single(211,o)
            if a[o]!=b[o]:return False
        return True
    if not span(range(4)):return trace
    n,p,v,m=a[:4]
    for o,valid in ((0,0<=n<=32),(1,0<=p<=3504),(2,v in (0,1)),(3,m==2)):
        single(211,o)
        if not valid:return trace
    single(211,0)
    if not span(range(4,4+8*n)):return trace
    single(211,1);span(range(260,260+p))
    return trace

def main():
    src=['@143','A=M','0;JMP']+CANDIDATE.read_text().splitlines()+[
        '(INIT)','@17767','D=A','@25648','M=D','@RETURN','0;JMP','(RETURN)','@RETURN','0;JMP']
    labels=first_pass(src);sym=labels.copy();words=[int(x,2) for x in second_pass(src,sym)];assert labels==sym
    rows=list(fixtures())
    # All small directed mismatches, all malformed bounds, representative
    # maximum-size equal/mismatch and randomized cases, then bus errors.
    cases=[(a,b,0) for a,b in rows[:71]]
    cases.extend((a,b,0) for a,b in rows[71::9])
    cases.extend((rows[1][0],rows[1][1],i) for i in (1,6,40))
    tool=ROOT.parent/'toolchain/iverilog/usr'
    if tool.exists():
        lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    else:cc=[shutil.which('iverilog')];vm=[shutil.which('vvp')]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in words+[0]*(32768-len(words))))
        with (d/'vectors').open('w') as f:
            f.write(f'{len(cases)}\n')
            for a,b,inject in cases:
                trace=read_trace(a,b)
                f.write(f'{expected(a,b)} {inject} {len(trace)}\n')
                f.write(' '.join(f'{x:04x}' for x in a+b)+'\n')
                f.write(' '.join(f'{x:07x}' for x in trace)+'\n')
        files=['hack_cpu.sv','hack_rom.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','tb_atx3_frame_compare.sv']
        subprocess.run(cc+['-g2012','-s','tb_atx3_frame_compare','-o',str(d/'tb')]+[str(ROOT/'Hardware'/f) for f in files],check=True)
        subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"vectors"}',f'+entry_pc={labels["ATX3_FRAME_COMPARE"]}',f'+return_pc={labels["RETURN"]}',f'+init_pc={labels["INIT"]}'],check=True,timeout=300)
if __name__=='__main__':main()
