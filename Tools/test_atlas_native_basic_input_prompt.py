"""Native optional INPUT prompt: immutable source descriptor and exact resume."""
import argparse,subprocess,tempfile
from pathlib import Path
from atlas_atx3_banked import ROOT
from hack_ref import Hack
from test_atlas_native_basic_input import InputCPU
from test_atlas_native_basic_for import assembled

class PromptCPU(InputCPU):
    def read(self,a):
        if 5869<=a<=5875:return Hack.read(self,a)
        return super().read(a)
    def write(self,a,v):
        if 5869<=a<=5875:return Hack.write(self,a,v)
        return super().write(a,v)

def run(rom,l,string_input=False):
    m=PromptCPU();steps=0
    def call(pc):
        nonlocal steps
        m.pc=pc
        for n in range(1500000):
            m.step(rom[m.pc])
            if m.pc==l['RETURN']:break
        else:raise AssertionError(('timeout',m.pc))
        steps+=n+1;return m.ram[4482:4486]
    source=''
    def start(src,budget=40):
        nonlocal source
        source=src;words=list(map(ord,source))
        m.ram[256:2304]=[0xdead]*2048;m.ram[256:256+len(words)]=words
        m.ram[4480:4486]=[l['RETURN'],len(words),0,99,99,99];m.ram[4600]=budget
        m.ram[5869:5876]=[0xdead]*7
        return call(0)
    def prompt(expected,target,line):
        assert m.ram[4482:4486]==[12,0,0,0],m.ram[4482:4486]
        assert m.ram[5847:5849]==[1,target] and m.ram[4619]==line
        ptr,n=m.ram[5869:5871]
        if expected:
            assert 256<=ptr<256+len(source) and ptr+n<=256+len(source)
            raw=''.join(map(chr,m.ram[ptr:ptr+n]))
            assert raw.replace('""','"')==expected,(raw,expected)
        else:assert n==0,(ptr,n)
        assert m.ram[256:256+len(source)]==list(map(ord,source))
    def resume(v):
        m.ram[5849]=v&65535;return call(l['BASIC_CONTROL_RESUME'])
    start('PRINT 7\nINPUT "First value";A\nINPUT "He said ""yes""";B\nEXIT A+B')
    prompt("First value",0,2);resume(20);prompt('He said "yes"',1,3)
    assert resume(22)==[1,42,1,0] and m.ram[4512]==7
    start('input "" ; a\nINPUT "  lower Case  " ; Z\nINPUT A\nEXIT Z')
    prompt("",0,1);resume(1);prompt("  lower Case  ",25,2);resume(42)
    prompt("",0,3);assert resume(0)==[1,42,0,0]
    start('INPUT "'+'x'*64+'";A\nEXIT A');prompt('x'*64,0,1);assert resume(-32768)==[1,32768,0,0]
    start('INPUT "'+'""'*32+'";A');prompt('"'*32,0,1);assert call(l['BASIC_CONTROL_CANCEL'])==[11,0,0,1]
    start('I=0\nWHILE I<2\nINPUT "Again";A\nI=I+1\nWEND\nEXIT A')
    prompt('Again',0,3);resume(5);prompt('Again',0,3);assert resume(9)==[1,9,0,0]
    for malformed in ('INPUT "x" A','INPUT "x",A','INPUT "x";A$$' if string_input else 'INPUT "x";A$','INPUT "x";B(1)','INPUT "x";A,B','INPUT "unclosed;A','INPUT "x";','INPUT "x";AA','INPUT "'+'x'*65+'";A','INPUT "a\tb";A','INPUT"x";A'):
        assert start('PRINT 8\n'+malformed)==[2,0,0,2],(malformed,m.ram[4482:4486])
        assert m.ram[5847]==0
    print("PASS native literal INPUT prompt cases, immutable source/descriptor",steps,"Hack steps",len(rom),"words")
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--baseline",action="store_true");a.add_argument("--rtl",action="store_true");a.add_argument("--verilator",default="verilator");opt=a.parse_args()
    args=dict(text=True,arrays=True,strings=True,slices=True,string_compare=True,interactive_input=True)
    rom,l=assembled(**args) if opt.baseline else assembled(**args,input_prompt=True)
    run(rom,l)
    if not opt.baseline:
        import test_atlas_native_basic_input as ordinary
        ordinary.InputCPU=PromptCPU
        ordinary.run(rom,l)
        import test_atlas_native_basic_string_compare as old
        old.CompareCPU=PromptCPU
        rows=old.fixtures()+old.slices()+old.strings()+old.arrays()+old.texts()
        steps=old.run(rom,l,rows)
        print(f"PASS {len(rows)} previous functional cases, {steps} actual Hack instruction steps")
        if opt.rtl:
            with tempfile.TemporaryDirectory() as temp:
                t=Path(temp)
                (t/'rom.hex').write_text(''.join(f'{v:04x}\n' for v in rom+[0]*(32768-len(rom))))
                subprocess.run([opt.verilator,'--binary','--timing','-Wno-fatal',
                                '--top-module','tb_native_basic_input','-GPROMPT_TEST=1','--Mdir',str(t/'obj'),
                                str(ROOT/'Hardware/hack_cpu.sv'),str(ROOT/'Hardware/tb_native_basic_input.sv')],check=True)
                subprocess.run([str(t/'obj/Vtb_native_basic_input'),f'+rom={t/"rom.hex"}',f'+return_pc={l["RETURN"]}'],check=True)
