"""Experimental native signed remainder, independent arithmetic oracle."""
import argparse,random,subprocess,tempfile
from pathlib import Path
from atlas_atx3_banked import ROOT
from hack_ref import Hack
from test_atlas_native_basic_input_prompt import PromptCPU
from test_atlas_native_basic_string_compare import num
from test_atlas_native_basic_for import assembled
class ModCPU(PromptCPU):
    def read(self,a):
        if a==5876:return Hack.read(self,a)
        return super().read(a)
    def write(self,a,v):
        if a==5876:return Hack.write(self,a,v)
        return super().write(a,v)
def fixtures():
    rows=[]
    def ok(expr,value):rows.append(('PRINT '+expr,1,0,[num(value)],0))
    def bad(expr,status):rows.append(('PRINT 11\nPRINT '+expr,status,0,[],2))
    def rem(a,b):return (-1 if a<0 else 1)*(abs(a)%abs(b))
    for a,b in [(7,3),(-7,3),(7,-3),(-7,-3),(-32768,-1),(-32768,32767),(32767,-32768),(-32768,-32768),(0,-32768)]:
        ok(f'{a} MOD {b}',rem(a,b))
    for expr,val in [("2+10 MOD 4",4),("10 MOD 4*3",6),("10*4 MOD 3",1),("10 MOD 4 MOD 2",0),("(2+10) MOD 5",2),("10 mod 3",1),("10\tMoD\t3",1),("8/3 MOD 2",0),("8 MOD 3/2",1),("- (7 MOD 3)",-1),("10 MOD (3+1)",2)]:ok(expr,val)
    for expr in ("7 MOD 0","7 MOD (1-1)"):bad(expr,8)
    for expr in ("7 MODX","7MOD 3","7 MOD3","7 MOD","7 MOD 3 4","7 % 3","7 MO 3","7 MODD 3"):bad(expr,2)
    rows.append(("A=7\nB=3\nIF A MOD B=1 THEN\nPRINT 42\nENDIF",1,0,[num(42)],0))
    rows.append(("DIM A(3)\nA(2)=42\nPRINT A(7 MOD 5)",1,0,[num(42)],0))
    rng=random.Random(1618)
    for _ in range(120):
        a,b=rng.randint(-32768,32767),rng.randint(-32768,32767)
        if b:ok(f'{a} MOD {b}',rem(a,b))
    return rows
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--baseline",action="store_true");p.add_argument("--rtl",action="store_true");p.add_argument("--verilator",default="verilator");opt=p.parse_args()
    args=dict(text=True,arrays=True,strings=True,slices=True,string_compare=True,interactive_input=True,input_prompt=True)
    rom,l=assembled(**args) if opt.baseline else assembled(**args,basic_mod=True)
    import test_atlas_native_basic_string_compare as old
    old.CompareCPU=ModCPU
    rows=fixtures()
    n=old.run(rom,l,rows);print("PASS signed MOD",len(rows),"native programs",n,"Hack steps",len(rom),"words")
    if not opt.baseline:
        rows=old.fixtures()+old.slices()+old.strings()+old.arrays()+old.texts()
        n=old.run(rom,l,rows);print("PASS prior",len(rows),"native programs",n,"Hack steps")
        if opt.rtl:
            with tempfile.TemporaryDirectory() as temp:
                t=Path(temp)
                (t/'rom.hex').write_text(''.join(f'{v:04x}\n' for v in rom+[0]*(32768-len(rom))))
                subprocess.run([opt.verilator,'--binary','--timing','-Wno-fatal',
                                '--top-module','tb_native_basic_input','-GPROMPT_TEST=1','-GMOD_TEST=1','--Mdir',str(t/'obj'),
                                str(ROOT/'Hardware/hack_cpu.sv'),str(ROOT/'Hardware/tb_native_basic_input.sv')],check=True)
                subprocess.run([str(t/'obj/Vtb_native_basic_input'),f'+rom={t/"rom.hex"}',f'+return_pc={l["RETURN"]}'],check=True)
