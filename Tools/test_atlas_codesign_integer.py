#!/usr/bin/env python3
"""Actual native BASIC integer arithmetic versus a test-only FPGA datapath."""
import argparse,hashlib,json,random,subprocess,tempfile
from pathlib import Path
from atlas_basic_division import enable_division
from atlas_basic_mod import enable_mod
from hackasm import first_pass,second_pass
from hack_ref import Hack
from test_atlas_codesign_crc import ROOT,HW,EXP,summary
source=enable_mod(enable_division((ROOT/'Software/os/native_basic_expr.asm').read_text()))
NATIVE=source[source.index('(BE_MULTIPLY)'):source.index('(BE_ADD)')]+source[source.index('(BEM_RESULT)'):source.index('(BEM_PROBE)')]
# Same dispatch wrapper before each exact native or test candidate entry.
DISPATCH='''@4293
D=M
@42
D=D-A
@BE_MULTIPLY
D;JEQ
@BE_DIVIDE
0;JMP
'''
CANDIDATE='''(BE_MULTIPLY)
(BE_DIVIDE)
@4295
D=M
@32520
M=D
@4294
D=M
@32521
M=D
@4293
D=M
@32522
M=D
@32523
D=M
@BAD
D;JNE
@32524
D=M
@BE_REPLACE_TOP
0;JMP
(BAD)
@8
D=A
@BE_RETURN
0;JMP
'''
STOP='(BE_REPLACE_TOP)\n@BE_REPLACE_TOP\n0;JMP\n(BE_RETURN)\n@BE_RETURN\n0;JMP\n'
def assemble(mode):
    lines=(DISPATCH+(NATIVE if mode==0 else CANDIDATE)+STOP).splitlines()
    labels=first_pass(lines);n=len(labels)
    words=[int(w,2) for w in second_pass(lines,labels)]
    assert len(labels)==n
    return words,labels['BE_REPLACE_TOP'],labels['BE_RETURN']
def oracle(op,a,b):
    if op==42:return a*b&65535,0
    if b==0:return 8,1
    q=abs(a)//abs(b)*(1 if (a<0)==(b<0) else -1)
    return (q if op==47 else a-q*b)&65535,0
def vectors():
    edge=[-32768,-32767,-257,-7,-3,-1,0,1,2,3,7,255,256,257,32766,32767]
    rng=random.Random(16122026)
    pairs=[(a,b) for a in edge for b in edge]
    pairs += [(rng.randrange(-32768,32768),rng.randrange(-32768,32768)) for _ in range(256)]
    return [(op,a,b,*oracle(op,a,b)) for a,b in pairs for op in (42,47,37)]
def run(iv,d,src,mode,w,data,*,expect_fail=False,mapped_lib=None):
    lib=iv/'lib/x86_64-linux-gnu/ivl'
    rom,ok,err=assemble(mode);exe=d/'bench'
    (d/'rom').write_text(''.join(f'{v:04x}\n' for v in rom))
    (d/'vectors').write_text(str(len(data))+'\n'+''.join(' '.join(f'{v&65535:04x}' for v in row)+'\n' for row in data))
    extra=[] if mapped_lib is None else [str(mapped_lib/f) for f in ('alm_sim.v','dff_sim.v','misc_sim.v','dsp_sim.v')]
    cp=subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_codesign_integer',
         f'-Ptb_atlas_codesign_integer.MODE={mode}',f'-Ptb_atlas_codesign_integer.RAM_WAIT={w}',
         f'-Ptb_atlas_codesign_integer.IO_WAIT={w}','-o',str(exe),str(HW/'hack_cpu.sv'),str(src),*extra,
         str(EXP/'tb_atlas_codesign_integer.sv')],capture_output=True,text=True)
    if cp.returncode:raise RuntimeError(cp.stderr)
    p=subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(exe),f'+rom={d/"rom"}',f'+fixture={d/"vectors"}',f'+ok={ok}',f'+err={err}',f'+words={len(rom)}'],capture_output=True,text=True,timeout=180)
    if expect_fail:assert p.returncode and 'integer mismatch' in p.stdout;return []
    if p.returncode:raise RuntimeError(p.stdout+p.stderr)
    rows=[]
    for line in p.stdout.splitlines():
        if line.startswith('RESULT '):
            v=list(map(int,line.split()[1:]));assert v[0]==len(rows);rows.append(v[1:])
    assert len(rows)==len(data) and 'PASS' in p.stdout
    if mode==0:
        for row,(op,a,b,wanted,error) in zip(rows,data):
            cpu=Hack();cpu.ram[4293]=op;cpu.ram[4294]=b&65535;cpu.ram[4295]=a&65535;n=0
            while cpu.pc not in (ok,err):
                cpu.step(rom[cpu.pc]);n+=1
                assert n<1000
            assert row[1]==n and cpu.d==wanted and cpu.pc==(err if error else ok)
    return rows
def main(args):
    iv=args.iverilog_root.resolve();src=EXP/'atlas_integer_math_experiment.sv';data=vectors()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        if args.mutations:
            mutations=[("mul","a*b","a+b"),("quotient","neg_quot?-q_next:q_next","neg_quot?-q_next:~q_next"),("negative remainder","neg_rem?-rem_next[15:0]","neg_rem?rem_next[15:0]"),("rounds","remaining<=5'd16","remaining<=5'd15")]
            for name,old,new in mutations:
                text=src.read_text();assert old in text
                mut=d/'mutant.sv';mut.write_text(text.replace(old,new,1))
                run(iv,d,mut,1,0,data[:768],expect_fail=True);print('REJECTED',name)
            return
        profiles=[]
        for mode in (0,1):
            for waits in (0,1,3):
                rows=run(iv,d,src,mode,waits,data)
                by_op={name:summary([r for r,(op,a,b,result,err) in zip(rows,data) if op==which and not err])
                       for name,which in [('mul',42),('div',47),('mod',37)]}
                by_op['zero_error']=summary([r for r,case in zip(rows,data) if case[-1]])
                profiles.append({'mode':mode,'wait':waits,'cases':len(rows),'summary':by_op,'rows':rows})
                print('PASS',mode,waits,{k:v['clocks'] for k,v in by_op.items()},flush=True)
    for i in range(3):
        for j,case in enumerate(data):
            if not case[-1]:assert profiles[i+3]['rows'][j][0]<profiles[i]['rows'][j][0]
    report={'schema':'atlas-codesign-integer-experiment-v1','boundary':'same dispatch and operand scratch to D/result or native status8 exit; synchronous-ROM Hack CPU; isolated local RAM and test MMIO; no production/peripheral timing claim','inputs':data,'native_sha256':hashlib.sha256(NATIVE.encode()).hexdigest(),'candidate_sha256':hashlib.sha256(CANDIDATE.encode()).hexdigest(),'profiles':profiles}
    if args.report:args.report.write_text(json.dumps(report,separators=(',',':'))+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');p.add_argument('--report',type=Path);p.add_argument('--mutations',action='store_true');main(p.parse_args())
