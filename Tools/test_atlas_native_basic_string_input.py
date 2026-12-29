"""Experimental native string INPUT: bounded immutable arena, actual Hack."""
import argparse,subprocess,tempfile
from pathlib import Path
from atlas_atx3_banked import ROOT
from hack_ref import Hack
from test_atlas_native_basic_mod import ModCPU
from test_atlas_native_basic_for import assembled

class StringInputCPU(ModCPU):
    def read(self,a):
        if 5877<=a<=5886 or 5900<=a<6144:return Hack.read(self,a)
        return super().read(a)
    def write(self,a,v):
        if 5877<=a<=5886 or 5900<=a<6144:return Hack.write(self,a,v)
        return super().write(a,v)

def run(rom,l):
    m=StringInputCPU();steps=0;source=""
    def call(pc):
        nonlocal steps
        m.pc=pc
        for n in range(1500000):
            m.step(rom[m.pc])
            if m.pc==l["RETURN"]:break
        else:raise AssertionError(("timeout",m.pc))
        steps+=n+1;return m.ram[4482:4486]
    def start(src,budget=60):
        nonlocal source
        source=src;m.ram[256:2304]=[0xdead]*2048
        m.ram[256:256+len(src)]=list(map(ord,src))
        m.ram[4480:4486]=[l["RETURN"],len(src),0,99,99,99];m.ram[4600]=budget
        m.ram[5877:5887]=[0xdead]*10;m.ram[5900:6144]=[0xdead]*244
        return call(0)
    def suspend(tgt,line,text=True):
        assert m.ram[4482:4486]==[12,0,0,0],m.ram[4482:4486]
        assert m.ram[5847:5849]==[1,tgt] and m.ram[4619]==line
        assert m.ram[5877]==int(text),m.ram[5877]
        assert m.ram[256:256+len(source)]==list(map(ord,source))
    def resume(s):
        m.ram[5857]=len(s);m.ram[5900:5932]=[0xdead]*32;m.ram[5900:5900+min(len(s),32)]=list(map(ord,s[:32]))
        return call(l["BASIC_CONTROL_RESUME_STRING"])
    def resume_num(v):
        m.ram[5849]=v&65535;return call(l["BASIC_CONTROL_RESUME"])
    def desc(var):
        i=ord(var)-65;return m.ram[5728+i],m.ram[5754+i],m.ram[5780+i]
    def decode(ptr,tag):
        if tag==0:return ptr
        return ''.join(map(chr,m.ram[ptr:ptr+tag-1])).replace('""','"')
    def output():
        return [decode(m.ram[4512+i],m.ram[4800+i]) for i in range(m.ram[4484])]
    program='INPUT "Name";A$\nB$=A$\nPRINT A$\nINPUT A$\nPRINT B$\nPRINT A$\nPRINT LEN(A$)\nPRINT ASC(B$)\nC$=MID$(B$,7,4)\nPRINT C$\nIF A$="World" THEN\nPRINT "OK"\nENDIF\nEXIT LEN(A$)'
    start(program);suspend(0,1);assert m.ram[5878]==5932
    resume('Atlas "16"');suspend(0,4)
    assert desc('A')==(5932,13,10) and desc('B')==desc('A')
    assert resume("World")==[1,5,7,0]
    assert output()==['Atlas "16"','Atlas "16"','World',5,65,'"16"','OK'],output()
    assert desc('A')==(5944,6,5) and desc('B')==(5932,13,10)
    start('INPUT A$\nPRINT A$\nPRINT LEN(A$)\nPRINT LEFT$(A$,0)\nPRINT RIGHT$(A$,0)\nIF A$="" THEN\nPRINT "Empty"\nENDIF\nEXIT 7')
    suspend(0,1);assert resume('')==[1,7,5,0] and output()==['',0,'','','Empty']
    start('INPUT A$\nINPUT A\nPRINT A$\nPRINT A\nEXIT A')
    suspend(0,1);resume('Number');suspend(0,2,False)
    assert resume_num(42)==[1,42,2,0] and output()==['Number',42]
    start('INPUT A$\nPRINT A$\nINPUT A$\nINPUT A$\nINPUT A$\nEXIT 99')
    for line in (1,3,4):
        suspend(0,line);resume('"'*32)
    suspend(0,5);before=m.ram[5932:6144].copy();last=desc('A')
    assert resume('"'*32)==[6,0,0,5]
    assert desc('A')==last and m.ram[5932:6144]==before and m.ram[5878]==6124
    # Exact capacity, empty descriptor at end, no read beyond committed arena.
    start('INPUT A$\nINPUT A$\nINPUT A$\nINPUT B$\nINPUT C$\nPRINT LEN(C$)\nIF C$="" THEN\nPRINT LEFT$(C$,0)\nENDIF\nINPUT D$')
    for line in (1,2,3):
        suspend(0,line);resume('"'*32)
    suspend(1,4);resume('x'*20);suspend(2,5)
    assert m.ram[5878]==6144
    resume('');suspend(3,10)
    assert desc('C')==(6144,1,0) and m.ram[5878]==6144
    before=m.ram[5932:6144].copy()
    assert resume('z')==[6,0,0,10] and m.ram[5932:6144]==before
    start('INPUT A$\nPRINT ASC(A$)\nPRINT RIGHT$(A$,1)\nEXIT LEN(A$)')
    suspend(0,1);assert resume('"')==[1,1,2,0] and output()==[34,'"']
    start('INPUT A$\nEXIT 0');suspend(0,1)
    assert resume_num(21)[0]==2 and m.ram[5754]==0
    start('PRINT "Withheld"\nINPUT S$\nEXIT 3')
    suspend(18,2);assert call(l['BASIC_CONTROL_CANCEL'])==[11,0,0,2] and m.ram[5878]==5932
    start('INPUT A$\nPRINT A$');suspend(0,1);before=m.ram[5932:6144].copy()
    assert resume('x\x01')==[2,0,0,1] and m.ram[5932:6144]==before
    for malformed in ('INPUT A $','INPUT A$$','INPUT A$(1)','INPUT "x";B$,C$','INPUT B$ extra'):
        assert start(malformed)==[2,0,0,1],(malformed,m.ram[4482:4486])
    print("PASS native string INPUT immutable arena",steps,"Hack instruction steps",len(rom),"words")
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--baseline",action="store_true");a.add_argument("--rtl",action="store_true");a.add_argument("--verilator",default="verilator");opt=a.parse_args()
    args=dict(text=True,arrays=True,strings=True,slices=True,string_compare=True,interactive_input=True,input_prompt=True,basic_mod=True)
    rom,l=assembled(**args) if opt.baseline else assembled(**args,string_input=True)
    run(rom,l)
    if not opt.baseline:
        import test_atlas_native_basic_input as ordinary
        ordinary.InputCPU=StringInputCPU
        ordinary.run(rom,l,string_input=True)
        import test_atlas_native_basic_input_prompt as prior_prompt
        prior_prompt.PromptCPU=StringInputCPU
        prior_prompt.run(rom,l,string_input=True)
        import test_atlas_native_basic_string_compare as old
        import test_atlas_native_basic_mod as mod
        old.CompareCPU=StringInputCPU
        rows=old.fixtures()+old.slices()+old.strings()+old.arrays()+old.texts()+mod.fixtures()
        steps=old.run(rom,l,rows);print(f"PASS {len(rows)} previous functional cases, {steps} actual Hack instruction steps")
        if opt.rtl:
            with tempfile.TemporaryDirectory() as temp:
                t=Path(temp)
                (t/'rom.hex').write_text(''.join(f'{v:04x}\n' for v in rom+[0]*(32768-len(rom))))
                subprocess.run([opt.verilator,'--binary','--timing','-Wno-fatal',
                                '--top-module','tb_native_basic_input','-GPROMPT_TEST=1','-GMOD_TEST=1','-GSTRING_INPUT_TEST=1','--Mdir',str(t/'obj'),
                                str(ROOT/'Hardware/hack_cpu.sv'),str(ROOT/'Hardware/tb_native_basic_input.sv')],check=True)
                subprocess.run([str(t/'obj/Vtb_native_basic_input'),f'+rom={t/"rom.hex"}',f'+return_pc={l["RETURN"]}'],check=True)
