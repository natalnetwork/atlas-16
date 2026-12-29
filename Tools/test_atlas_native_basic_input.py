"""Cooperative native BASIC INPUT: real Hack suspension and resume fixtures."""
import argparse,subprocess,tempfile
from pathlib import Path
from atlas_atx3_banked import ROOT
from hack_ref import Hack
from test_atlas_native_basic_string_compare import CompareCPU
from test_atlas_native_basic_for import assembled

class InputCPU(CompareCPU):
    def read(self,a):
        if 5847<=a<=5865:return Hack.read(self,a)
        return super().read(a)
    def write(self,a,v):
        if 5847<=a<=5865:return Hack.write(self,a,v)
        return super().write(a,v)

def run(rom,l,string_input=False):
    m=InputCPU();steps=0
    def call(pc):
        nonlocal steps
        m.pc=pc
        for n in range(1500000):
            m.step(rom[m.pc])
            if m.pc==l['RETURN']:break
        else:raise AssertionError(('timeout',m.pc))
        steps+=n+1
        return m.ram[4482:4486]
    def start(src,budget=40):
        words=list(map(ord,src))
        m.ram[256:2304]=[0xdead]*2048
        m.ram[256:256+len(words)]=words
        m.ram[4480:4486]=[l['RETURN'],len(words),0,99,99,99]
        m.ram[4600]=budget
        return call(0)
    def suspend(target,line):
        assert m.ram[4482:4486]==[12,0,0,0],m.ram[4482:4486]
        assert m.ram[5847:5849]==[1,target],m.ram[5847:5849]
        assert m.ram[4619]==line
    def resume(value):
        m.ram[5849]=value&65535
        return call(l['BASIC_CONTROL_RESUME'])
    start('PRINT 7\nINPUT A\nPRINT A\nEXIT A')
    suspend(0,2);assert m.ram[4250]==0
    assert resume(-32768)==[1,32768,2,0]
    assert m.ram[4512:4514]==[7,32768] and m.ram[4250]==1
    assert m.ram[5847]==0
    start('A=17\n input \t a \t\nINPUT Z\nEXIT A+Z')
    suspend(0,2);assert m.ram[4224]==17
    resume(20);suspend(25,3)
    assert resume(22)==[1,42,0,0]
    start('I=0\nWHILE I<2\nINPUT A\nPRINT A\nI=I+1\nWEND\nEXIT I')
    suspend(0,3);resume(1);suspend(0,3)
    assert resume(2)==[1,2,2,0] and m.ram[4512:4514]==[1,2]
    start('PRINT 9\nINPUT B\nEXIT B')
    suspend(1,2);assert call(l['BASIC_CONTROL_CANCEL'])==[11,0,0,2] and m.ram[5847]==0
    assert m.ram[4251]==0
    assert start('PRINT 42')==[1,0,1,0]
    for x in ('INPUT','INPUT A$$' if string_input else 'INPUT A$','INPUT B(1)','INPUT XY','INPUT A,B','INPUTX A','INPUT A=1','INPUT 1'):
        assert start('PRINT 8\n'+x)==[2,0,0,2],(x,m.ram[4482:4486])
    assert start('IF 0 THEN\nINPUT A\nENDIF\nEXIT 7')==[1,7,0,0]
    assert start('INPUT A\nPRINT 1',1)==[12,0,0,0]
    assert resume(0)==[7,0,0,2]
    assert call(l['BASIC_CONTROL_RESUME'])[0]==2
    import random
    rnd=random.Random(1616)
    valid = [('0',0),('+0',0),('-0',0),('32767',32767),('-32768',-32768),
             ('+32767',32767),('000001',1),('-00001',-1)]
    valid += [(str(v),v) for v in (rnd.randint(-32768,32767) for _ in range(250))]
    invalid=['','+','-','32768','-32769','+32768','999999','-99999',' 1','1 ','1x','--1','1.2','1+2','+ 1','1234567','-1234567','\x00','\x80']
    for src,expected in valid+[(t,None) for t in invalid]:
        m.ram[5851:5857]=[0xdead]*6
        m.ram[5851:5851+min(len(src),6)]=list(map(ord,src[:6]))
        m.ram[5857]=len(src);m.ram[5859]=l['RETURN'];m.ram[5849]=0xbeef
        call(l['BASIC_CONTROL_PARSE_INPUT'])
        assert m.ram[5858]==(2 if expected is None else 1),(src,m.ram[5858])
        assert m.ram[5849]==(0xbeef if expected is None else expected&65535),(src,m.ram[5849])
    print("PASS native INPUT suspension/resume/cancel and",len(valid)+len(invalid),"strict decimal cases",steps,"Hack steps,",len(rom),"words")


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--baseline',action='store_true');p.add_argument('--rtl',action='store_true');p.add_argument('--verilator',default='verilator');a=p.parse_args()
    args=dict(text=True,arrays=True,strings=True,slices=True,string_compare=True)
    rom,l=assembled(**args) if a.baseline else assembled(**args,interactive_input=True)
    run(rom,l)
    if not a.baseline:
        from test_atlas_native_basic_string_compare import fixtures as comparisons, slices, strings, arrays, texts, run as regression
        # The old test CPU needs only the new active-flag write at program entry.
        # Use the same address guard as the input-specific fixtures.
        import test_atlas_native_basic_string_compare as old
        old.CompareCPU=InputCPU
        rows=comparisons()+slices()+strings()+arrays()+texts()
        steps=regression(rom,l,rows)
        print(f"PASS {len(rows)} previous functional programs, {steps} actual Hack steps with experimental INPUT profile")

        if a.rtl:
            with tempfile.TemporaryDirectory() as temp:
                t=Path(temp)
                (t/'rom.hex').write_text(''.join(f'{v:04x}\n' for v in rom+[0]*(32768-len(rom))))
                subprocess.run([a.verilator,'--binary','--timing','-Wno-fatal',
                                '--top-module','tb_native_basic_input','--Mdir',str(t/'obj'),
                                str(ROOT/'Hardware/hack_cpu.sv'),str(ROOT/'Hardware/tb_native_basic_input.sv')],check=True)
                subprocess.run([str(t/'obj/Vtb_native_basic_input'),f'+rom={t/"rom.hex"}',f'+return_pc={l["RETURN"]}'],check=True)
