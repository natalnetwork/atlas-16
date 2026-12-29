"""Native PRINT literal descriptor oracle and actual CPU RTL."""
import argparse,random,subprocess,tempfile,shutil
from pathlib import Path
from test_atlas_native_basic_for import ForCPU,assembled,cases as for_cases,old_fixtures,expected_index
from hack_ref import Hack
from atlas_atx3_banked import ROOT

# Outputs are (raw descriptor pointer or value, tag, rendered meaning).
def text_at(source,raw,after=0):
    pos=source.index('"'+raw+'"',after)+1
    return (256+pos,len(raw)+1,raw.replace('""','"'))
def num(v):return (v&65535,0,str(v))
def fixtures():
    rows=[]
    def success(s,outs,ret=0):rows.append((s,1,ret&65535,outs,0))
    def bad(s,st,line):rows.append((s,st,0,[],line))
    s='PRINT "Hallo Atlas16!"\nPRINT 42\nEXIT 7';success(s,[text_at(s,"Hallo Atlas16!"),num(42)],7)
    s='print "aBc ""Hello"" ! "  \t\nPRINT ""\nPRINT -32768';success(s,[text_at(s,'aBc ""Hello"" ! '),text_at(s,'' ,s.index('\n')+1),num(-32768)])
    s='PRINT ""';success(s,[text_at(s,'')])
    s='PRINT """"';success(s,[text_at(s,'""')])
    s='FOR A=1 TO 3\nPRINT "Hi"\nPRINT A\nNEXT A\nEXIT A';success(s,sum(([text_at(s,"Hi"),num(n)] for n in range(1,4)),[]),3)
    s='A=5\nIF A=5 THEN\nPRINT "YES"\nELSE\nPRINT "NO"\nENDIF';success(s,[text_at(s,"YES")])
    s='PRINT "X"\r\nPRINT 0\r\nPRINT "X"';success(s,[text_at(s,"X"),num(0),text_at(s,"X",s.index('\n')+1)])
    s='PRINT "'+'a'*120+'"';success(s,[text_at(s,'a'*120)])
    final='PRINT "END OF SOURCE"';n=2048-len(final)
    prefix='REM '+('x'*120)+'\n'
    s=prefix*(n//len(prefix))
    remain=n-len(s);assert remain>=5
    s+='REM '+('x'*(remain-5))+'\n'+final;assert len(s)==2048
    success(s,[text_at(s,"END OF SOURCE")])
    s='PRINT "X"\nPRINT ""\nPRINT "Y"\nPRINT ""';success(s,[text_at(s,"X"),text_at(s,'' ,s.index('\n')+1),text_at(s,"Y"),text_at(s,'',s.rindex('\n')+1)])
    s='FOR A=1 TO 64\nPRINT "X"\nNEXT A';success(s,[text_at(s,"X")]*64)
    bad('FOR A=1 TO 65\nPRINT "X"\nNEXT A',6,2)
    bad('PRINT "no close',2,1);bad('PRINT "yes" + 1',2,1)
    bad('PRINT "tab\tinside"',2,1);bad('PRINT "yes"X',2,1)
    bad('PRINT "bad""',2,1);bad('PRINT "first"\nPRINT Z',4,2)
    bad('PRINT 42\nPRINT "bad',2,2)
    # Adjacent identical numeric values and string pointers are not types
    # inferred from the numeric word; tags must be explicitly published.
    s='PRINT 263\nPRINT "same"\nPRINT 263';success(s,[num(263),text_at(s,"same"),num(263)])
    rng=random.Random(1629)
    for _ in range(50):
        strings=[''.join(rng.choice(' abcdXYZ019"!?') for _ in range(rng.randrange(24))) for _ in range(3)]
        raw=[x.replace('"','""') for x in strings]
        s='\n'.join(f'PRINT "{x}"\nPRINT {i}' for i,x in enumerate(raw))
        out=[];pos=0
        for i,x in enumerate(raw):
            entry=text_at(s,x,pos);out+=[entry,num(i)];pos=s.index('\n',entry[0]-256)+1
        success(s,out)
    return rows

class TextCPU(ForCPU):
    def read(self,a):
        if 4800<=a<4864 or a==4688:return Hack.read(self,a)
        return super().read(a)
    def write(self,a,v):
        if 4800<=a<4864 or a==4688:return Hack.write(self,a,v)
        return super().write(a,v)

def main():
    p=argparse.ArgumentParser();p.add_argument("--baseline",action="store_true");p.add_argument("--rtl",action="store_true");a=p.parse_args()
    rom,l=assembled() if a.baseline else assembled(text=True)
    m=TextCPU();steps=0;rows=[(s,2048,st,ret,outs,err) for s,st,ret,outs,err in fixtures()]
    prior=for_cases()+old_fixtures();ntext=len(rows)
    rows += [(s,b,st,ret,[num(v) for v in outs],err) for s,b,st,ret,outs,err in prior]
    for i,(s,budget,st,ret,outs,errline) in enumerate(rows):
        words=list(map(ord,s));m.ram[256:2304]=[0xdead]*2048;m.ram[256:256+min(2048,len(words))]=words[:2048]
        m.ram[4480:4486]=[l["RETURN"],len(words),0,99,99,99];m.ram[4600]=budget;m.pc=0
        for n in range(1500000):
            m.step(rom[m.pc])
            if m.pc==l["RETURN"]:break
        else:raise AssertionError(("timeout",s))
        steps+=n+1;got=m.ram[4482:4486]
        assert got==[st,ret,len(outs),errline],(i,s,got,[st,ret,len(outs),errline])
        assert m.ram[4512:4512+len(outs)]==[o[0] for o in outs]
        assert m.ram[4800:4800+len(outs)]==[o[1] for o in outs],(i,s,m.ram[4800:4800+len(outs)],outs)
        assert m.ram[256:256+min(2048,len(words))]==words[:2048] and m.ram[4600]==budget
        idx=expected_index(s) if i>=ntext+len(for_cases()) and 1<=budget<=8192 else None
        if idx is not None:assert m.ram[2304:2304+len(idx)]==idx
        for ptr,tag,meaning in outs:
            if tag:assert ''.join(map(chr,m.ram[ptr:ptr+tag-1])).replace('""','"')==meaning
    print(f"PASS native literal PRINT {len(rows)} programs, {steps} actual Hack instruction steps, {len(rom)} ROM words")
    if a.rtl:
        tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)] if tool.exists() else [shutil.which("iverilog")]
        vm=[str(tool/"bin/vvp"),"-M",str(lib)] if tool.exists() else [shutil.which("vvp")]
        with tempfile.TemporaryDirectory() as td:
            t=Path(td);(t/"rom.hex").write_text("".join(f"{w:04x}\n" for w in rom+[0]*(32768-len(rom))))
            def words(a):return " ".join(f"{w:04x}" for w in a)+"\n"
            with (t/"vectors").open("w") as f:
                f.write(f"{len(rows)}\n")
                for i,(s,budget,st,ret,outs,err) in enumerate(rows):
                    idx=expected_index(s) if i>=ntext+len(for_cases()) and 1<=budget<=8192 else None
                    idx=idx or []
                    f.write(f"{len(s)} {budget} {st} {ret} {len(outs)} {err} {len(idx)}\n"+words(list(map(ord,s[:2048])))+words([o[0] for o in outs])+words([o[1] for o in outs])+words(idx))
            subprocess.run(cc+["-g2012","-s","tb_native_basic_control","-Ptb_native_basic_control.FOR_TEST=1","-Ptb_native_basic_control.TEXT_TEST=1","-o",str(t/"tb"),str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/tb_native_basic_control.sv")],check=True)
            subprocess.run(vm+[str(t/"tb"),f"+rom={t/'rom.hex'}",f"+fixture={t/'vectors'}",f"+return_pc={l['RETURN']}"],check=True,timeout=600)
if __name__=="__main__":main()
