#!/usr/bin/env python3
"""Isolated current native Hack routine counts, NOT FPGA timing."""
import hashlib, json, random, statistics, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'Tools'), str(ROOT/'Software/tools')]
from hack_ref import Hack
from hackasm import first_pass, second_pass, strip_line
from atlas_basic_division import enable_division
from atlas_basic_mod import enable_mod
from atlas_dos_snapshot import crc_routine
rng=random.Random(16122026)
class Meter(Hack):
    def __init__(self):
        super().__init__();self.reads=0;self.writes=0
    def read(self,a):
        self.reads+=1;return super().read(a)
    def write(self,a,v):
        self.writes+=1;return super().write(a,v)

def assemble(s):
    lines=s.splitlines(); labels=first_pass(lines); n=len(labels)
    words=[int(w,2) for w in second_pass(lines,labels)]
    assert len(labels)==n,'unresolved symbol'
    return labels,words
def run(s,entry,exits,initial):
    labels,words=assemble(s);cpu=Meter();cpu.pc=labels[entry]
    for i,x in initial.items():cpu.ram[i]=x&65535
    targets={labels[x]:x for x in exits}
    count=0
    while cpu.pc not in targets:
        assert count<100000 and cpu.pc<len(words),('runaway',entry,cpu.pc)
        cpu.step(words[cpu.pc]);count+=1
    return cpu,targets[cpu.pc], [count,cpu.reads,cpu.writes]

def summarize(rows):
    return {k:{'min':min(v),'median':statistics.median(v),'max':max(v)} for k,v in zip(('retirements','read_intents','write_intents'),zip(*rows))}
s=enable_mod(enable_division((ROOT/'Software/os/native_basic_expr.asm').read_text()))
arith=s[s.index('(BE_MULTIPLY)'):s.index('(BE_ADD)')]+s[s.index('(BEM_RESULT)'):s.index('(BEM_PROBE)')]+ '(BE_REPLACE_TOP)\n@BE_REPLACE_TOP\n0;JMP\n(BE_RETURN)\n@BE_RETURN\n0;JMP\n'
# Entrypoint after operation dispatch and operand fetch; stops before stack replacement.
edge=[-32768,-32767,-257,-7,-3,-1,0,1,2,3,7,255,256,257,32766,32767]
pairs=[(a,b) for a in edge for b in edge]+[(rng.randrange(-32768,32768),rng.randrange(-32768,32768)) for _ in range(256)]
rows={k:[] for k in ('mul','div','mod','divide_zero','mod_zero')}
for a,b in pairs:
    for op in ('mul','div','mod'):
        cpu,target,c=run(arith,'BE_MULTIPLY' if op=='mul' else 'BE_DIVIDE',('BE_REPLACE_TOP','BE_RETURN'),{4295:a,4294:b,4293:{'mul':42,'div':47,'mod':37}[op]})
        if op!='mul' and b==0:
            assert target=='BE_RETURN' and cpu.d==8
            rows['divide_zero' if op=='div' else 'mod_zero'].append(c);continue
        if op=='mul':want=a*b
        else:
            q=(abs(a)//abs(b))*(1 if (a<0)==(b<0) else -1)
            want=q if op=='div' else a-q*b
        assert target=='BE_REPLACE_TOP' and cpu.d==want&65535,(a,b,op,cpu.d,want)
        rows[op].append(c)
crc=crc_routine()+'(DONE)\n@DONE\n0;JMP\n'
lab,_=assemble(crc)
# Independent direct MSB-first bit oracle.
def oracle(data):
    state=0xffffffff
    for word in data:
        for i in range(15,-1,-1):
            feedback=((state>>31)^(word>>i))&1
            state=(state<<1)&0xffffffff
            if feedback:state^=0x04c11db7
    return state
patterns=[[0]*19,[65535]*19,[0xaaaa]*19,[0x5555]*19]+[[1<<(j%16) if i==j//16 else 0 for i in range(19)] for j in range(304)]+[[rng.randrange(65536) for _ in range(64)] [:19] for _ in range(64)]
cr=[]
for data in patterns:
    cpu,target,count=run(crc,'SNAP_CRC',('DONE',),{299:lab['DONE'],**dict(enumerate(data,450))})
    assert cpu.ram[281]<<16|cpu.ram[282]==oracle(data)
    cr.append(count)
output={'measurement':'actual isolated assembly source; classic Hack functional retirements/read-write intents, not clock timing. Entry after operand setup and dispatch; excludes stack replace, call/setup, record copy, bank switch, interrupts and bus waits. CRC is actual WIDE_CHECK_CRC source prior to register relocation/label rename.', 'source_sha256':{'arith':hashlib.sha256(arith.encode()).hexdigest(),'crc':hashlib.sha256(crc_routine().encode()).hexdigest()},'arithmetic':{k:{'cases':len(v),**summarize(v)} for k,v in rows.items()},'crc':{'cases':len(cr),**summarize(cr)}}
print(json.dumps(output,indent=2))
