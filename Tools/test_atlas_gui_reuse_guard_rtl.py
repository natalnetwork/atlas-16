"""Independent transition matrix on real CPU and protected bank adapter."""
import shutil,subprocess,tempfile,random
from pathlib import Path
from test_atlas_gui_frame_compare import ROOT,CANDIDATE,fixtures,expected,first_pass,second_pass
from test_atlas_gui_frame_compare_rtl import read_trace
GUARD=ROOT/'Software/os/atx3_gui_reuse_guard_candidate.asm'
FIELDS=(20,2785,2805,2806,13722,3000,3001,3034,3035,13744,13746,
        0x6470,0x6474,13747,24709,0x620a,0x6007,155,2801,2802,2804,
        3509,3510,3511,3512,3513,3514,3515)

def base(kind,bank=0):
    x=dict(zip(FIELDS,(2,1,2,bank,0,1,0,14,17,0,0,0,0,0,0x8004,0,0,
        13,1,2,1,0xbeef,1,bank,0,0,14,17)))
    if kind==1:x[155]=14
    if kind==2:x[3510]=2;x[2806]=1-bank
    return x

def context(x):
    return (x[20]==2 and x[2785]==1 and x[2805]==2 and x[2806] in (0,1)
            and x[3511] in (0,1) and x[13722] in (0,1) and x[13722]==x[3512]
            and x[3000]==1 and x[3001] in (0,1) and x[3001]==x[3513]
            and x[3034]==x[3514] and x[3035]==x[3515]
            and not any(x[a] for a in (13744,13746,0x6470,13747,0x620a,0x6007))
            and not x[0x6474]&1 and x[24709]&0x8007==0x8004)

def reference(kind,inp,a,b,mutate=False):
    x=inp.copy();prior=x[3510];x[3510]=0;trace=[]
    if kind==0:
        if x[13746]==0:
            for dst,src in zip(range(3511,3516),(2806,13722,3001,3034,3035)):x[dst]=x[src]
            if context(x):x[3510]=1
    elif kind==1:
        if (prior==1 and x[155]==14 and x[2801] in (1,2) and x[2802]==2
                and x[2806]==x[3511] and context(x)):x[3510]=2
    else:
        x[3509]=0
        if (prior==2 and x[155]==13 and x[2804]==1 and x[2801] in (1,2)
                and x[2802]==2 and (x[2806]+x[3511])&65535==1 and context(x)):
            trace=read_trace(a,b);x[3509]=expected(a,b) if not mutate else 0
    return tuple(x[i] for i in range(3509,3516)),trace

def rows():
    rng=random.Random(0xB16B);a=list(fixtures())[1][0];b=a.copy();b[260]^=1
    for kind in (0,1,2):
        for bank in (0,1):
            x=base(kind,bank);yield kind,x,a,a,0,False
            for field in FIELDS:
                for v in (0,1,2,3,0xffff,0x8000):
                    if v==x[field]:continue
                    y=x.copy();y[field]=v;yield kind,y,a,a,0,False
        for _ in range(24):
            x=base(kind);field=rng.choice(FIELDS);x[field]=rng.randrange(65536)
            yield kind,x,a,b,0,False
    yield 2,base(2),a,b,0,False
    yield 2,base(2),a,a,0,True
    for inject in (1,11,40):yield 2,base(2),a,a,inject,False

def main():
    src=['@143','A=M','0;JMP']+CANDIDATE.read_text().splitlines()+GUARD.read_text().splitlines()+[
        '(INIT)','@17767','D=A','@25648','M=D','@RETURN','0;JMP','(RETURN)','@RETURN','0;JMP']
    labels=first_pass(src);sym=labels.copy();words=[int(x,2) for x in second_pass(src,sym)];assert labels==sym
    cases=list(rows());tool=ROOT.parent/'toolchain/iverilog/usr'
    if tool.exists():
        lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    else:cc=[shutil.which('iverilog')];vm=[shutil.which('vvp')]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in words+[0]*(32768-len(words))))
        with (d/'vectors').open('w') as f:
            f.write(f'{len(cases)}\n')
            for kind,inp,a,b,inject,mutate in cases:
                out,trace=reference(kind,inp,a,b,mutate)
                f.write(f'{kind} {inject} {int(mutate)} {len(trace)} {len(inp)}\n')
                for addr,value in inp.items():f.write(f'{addr:04x} {value:04x}\n')
                f.write(' '.join(f'{v:04x}' for v in out)+'\n')
                f.write(' '.join(f'{v:04x}' for v in a+b)+'\n')
                f.write(' '.join(f'{v:07x}' for v in trace)+'\n')
        files=['hack_cpu.sv','hack_rom.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','tb_atx3_reuse_guard.sv']
        subprocess.run(cc+['-g2012','-s','tb_atx3_reuse_guard','-o',str(d/'tb')]+[str(ROOT/'Hardware'/f) for f in files],check=True)
        subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"vectors"}',
            f'+arm_pc={labels["GFX_REUSE_ARM"]}',f'+begin_pc={labels["GFX_REUSE_BEGIN"]}',
            f'+try_pc={labels["GFX_REUSE_TRY"]}',f'+return_pc={labels["RETURN"]}',f'+init_pc={labels["INIT"]}'],check=True,timeout=300)
if __name__=='__main__':main()
