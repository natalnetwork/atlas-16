#!/usr/bin/env python3
"""Compare exact native CRC19 routine to isolated, test-only MMIO datapaths."""
import argparse, hashlib, json, random, statistics, subprocess, tempfile
from pathlib import Path
from atlas_dos_snapshot import crc_routine
from hackasm import first_pass, second_pass
from hack_ref import Hack

ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/'Hardware'
EXP=HW/'experimental'
BASE=crc_routine()
# Identical input buffer, result words and indirect return address.
CANDIDATE="""(SNAP_CRC)
@32512
M=0
@450
D=A
@280
M=D
(LOOP)
@280
A=M
D=M
@32513
M=D
@280
MD=M+1
@469
D=D-A
@LOOP
D;JLT
@32514
D=M
@281
M=D
@32515
D=M
@282
M=D
@299
A=M
0;JMP
"""
STOP="(DONE)\n@DONE\n0;JMP\n"

def assemble(source):
    lines=(source+STOP).splitlines()
    labels=first_pass(lines); n=len(labels)
    words=[int(w,2) for w in second_pass(lines,labels)]
    assert len(labels)==n and labels['SNAP_CRC']==0, "unresolved label"
    return words,labels['DONE']

def oracle(data):
    state=0xffffffff
    for word in data:
        for i in range(15,-1,-1):
            feedback=((state>>31)^(word>>i))&1
            state=(state<<1)&0xffffffff
            if feedback:state^=0x04c11db7
    return state

def vectors():
    # Fixed corner patterns, distributed single bits and seeded random.
    rng=random.Random(16122026)
    data=[[0]*19,[65535]*19,[0xaaaa]*19,[0x5555]*19,
          list(range(19)),[65535-i for i in range(19)]]
    data += [[1<<(b%16) if i==b//16 else 0 for i in range(19)] for b in (0,15,16,31,144,151,159,288,303)]
    data += [[rng.randrange(65536) for _ in range(19)] for _ in range(17)]
    return data

def summary(rows):
    return {key:{'min':min(v),'median':statistics.median(v),'max':max(v)}
          for key,v in zip(('clocks','retirements','read_intents','write_intents','hold_clocks','io_hold_clocks'),zip(*rows))}

def execute(tool,d,source,mode,ram_wait,io_wait,data,*,mapped_lib=None,expect_fail=False):
    lib=tool/'lib/x86_64-linux-gnu/ivl'
    (d/'vectors').write_text(str(len(data))+'\n'+''.join(' '.join(f'{v:04x}' for v in x)+f' {oracle(x):08x}\n' for x in data))
    rom,stop=assemble(BASE if mode==0 else CANDIDATE)
    (d/'rom').write_text(''.join(f'{w:04x}\n' for w in rom))
    exe=d/'bench'
    extra=[] if mapped_lib is None else ['-DATLAS_CRC_MAPPED',*[str(mapped_lib/f) for f in ('alm_sim.v','dff_sim.v','misc_sim.v')]]
    cp=subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_codesign_crc',
          f'-Ptb_atlas_codesign_crc.MODE={mode}',f'-Ptb_atlas_codesign_crc.RAM_WAIT={ram_wait}',
          f'-Ptb_atlas_codesign_crc.IO_WAIT={io_wait}','-o',str(exe),str(HW/'hack_cpu.sv'),str(source),
          *extra,str(EXP/'tb_atlas_codesign_crc.sv')],capture_output=True,text=True)
    if cp.returncode:raise RuntimeError(cp.stderr)
    p=subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe),f'+rom={d/"rom"}',f'+fixture={d/"vectors"}',f'+stop={stop}',f'+words={len(rom)}'],capture_output=True,text=True,timeout=180)
    if expect_fail:
        assert p.returncode and ('CRC mismatch' in p.stdout or 'retire while device busy' in p.stdout or 'timeout' in p.stdout),p.stdout+p.stderr
        return p.stdout.splitlines()[0].split('case')[0].strip()
    if p.returncode:raise RuntimeError(p.stdout+p.stderr)
    rows=[]
    for line in p.stdout.splitlines():
        if line.startswith('RESULT '):
            v=list(map(int,line.split()[1:]));assert v[0]==len(rows)
            rows.append(v[1:])
    assert len(rows)==len(data) and 'PASS' in p.stdout
    if mode==0:
        # The actual classic oracle and synchronous RTL must retire same code.
        for row,x in zip(rows,data):
            cpu=Hack();cpu.ram[450:469]=x;cpu.ram[299]=stop
            n=0
            while cpu.pc!=stop:
                cpu.step(rom[cpu.pc]);n+=1
                assert n<20000
            assert row[1]==n and ((cpu.ram[281]<<16)|cpu.ram[282])==oracle(x)
    return rows

def main(args):
    tool=args.iverilog_root
    scenarios=[(0,0,0),(0,1,0),(0,3,0),(1,0,0),(1,1,1),(1,3,3),(2,0,0),(2,1,1),(2,3,3)]
    data=vectors();source=EXP/'atlas_crc32_experiment.sv'
    result=[]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        if args.mutations:
            mutations=[("poly", "04c11db7","04c11db6",1),("parallel_poly","04c11db7","04c11db6",2),
                       ("serial_rounds","remaining<=5'd16","remaining<=5'd15",1),
                       ("reset_seed","32'hffffffff","32'hfffffffe",2)]
            for name,old,new,mode in mutations:
                text=source.read_text();assert old in text
                mut=d/'mutant.sv';mut.write_text(text.replace(old,new))
                why=execute(tool,d,mut,mode,0,0,data[:4],expect_fail=True)
                print('REJECTED',name,why)
            return
        for mode,ram_wait,io_wait in scenarios:
            rows=execute(tool,d,source,mode,ram_wait,io_wait,data)
            profile={'mode':mode,'ram_wait':ram_wait,'io_wait':io_wait,'cases':len(rows),'summary':summary(rows),'rows':rows}
            result.append(profile);print('PASS',mode,ram_wait,io_wait,profile['summary']['clocks'],flush=True)
    assert len(result)==9
    for idx in range(3):
        for j in range(len(data)):
            assert result[3+idx]['rows'][j][0] < result[idx]['rows'][j][0] and result[6+idx]['rows'][j][0] < result[idx]['rows'][j][0]
    report={'schema':'atlas-codesign-crc-experiment-v1','boundary':'native SNAP_CRC entry with prefilled 19-word buffer to indirect return, current exact source; hypothetical local MMIO fixture; real Hack CPU synchronous fetch; configurable modeled wait clocks; not physical timing or fitted resources','sources':{'baseline':hashlib.sha256(BASE.encode()).hexdigest(),'candidate':hashlib.sha256(CANDIDATE.encode()).hexdigest()},'inputs':data,'expected':[f'{oracle(x):08x}' for x in data],'profiles':result}
    if args.report:args.report.write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');p.add_argument('--report',type=Path);p.add_argument('--mutations',action='store_true');main(p.parse_args())
