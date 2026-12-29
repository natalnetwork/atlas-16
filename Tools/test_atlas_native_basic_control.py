#!/usr/bin/env python3
"""Independent expected control-flow programs on actual native Hack code.

The host constructs source and expected output only; the assembly on CPU
builds the line index, matches blocks and executes statements itself.
"""
import argparse,random,re,subprocess,tempfile,shutil
from pathlib import Path
from hack_ref import Hack
from atlas_atx3_banked import ROOT,first_pass,second_pass
SRC=ROOT/"Software/os/native_basic_control.asm"

def fixtures():
    out=[
        ("",1,1,0,[],0),("PRINT 1",1,1,0,[1],0),
        ("IF 1 THEN\nPRINT 7\nENDIF",3,1,0,[7],0),
        ("IF 0 THEN\nPRINT Z\nENDIF\nPRINT 8",2,1,0,[8],0),
        ("IF 0 THEN\nPRINT Z\nELSE\nPRINT 2\nENDIF",3,1,0,[2],0),
        ("IF 1 THEN\nPRINT 1\nELSE\nPRINT Z\nENDIF\nEXIT 4",4,1,4,[1],0),
        ("a=0\nwhile A<3\nprint a\na=a+1\nwend\nexit A",20,1,3,[0,1,2],0),
        ("WHILE 0\nPRINT Z\nWEND\nPRINT 9",2,1,0,[9],0),
        ("A=0\nWHILE A<4\nIF A=2 THEN\nPRINT 42\nELSE\nPRINT A\nENDIF\nA=A+1\nWEND\nEXIT A",50,1,4,[0,1,42,3],0),
        ("A=0\nWHILE A<2\nB=0\nWHILE B<3\nPRINT A*10+B\nB=B+1\nWEND\nA=A+1\nWEND",60,1,0,[0,1,2,10,11,12],0),
        ("IF -32768<32767 THEN\nPRINT 1\nENDIF\nIF 32767<-32768 THEN\nPRINT Z\nELSE\nPRINT 2\nENDIF",12,1,0,[1,2],0),
        ("\tIf \t(3*4) = 12 \tThEn\t \r\n  PRINT 3\r\n  eNdIf \t",5,1,0,[3],0),
        ("' IF 0 THEN\nREM WHILE 0\nPRINT 5",3,1,0,[5],0),
        ("A=0\nWHILE A<4\nIF A=1 THEN\nEXIT A\nELSE\nA=A+1\nENDIF\nWEND",30,1,1,[],0),
        ("PRINT 5\nIF 1 THEN\nENDIF\nPRINT 6",3,7,0,[],4),
        ("WHILE 1\nWEND",4,7,0,[],1),
        ("PRINT 8\nWHILE 1\nPRINT 9\nWEND",5,7,0,[],3),
        ("PRINT 3\nIF Z=0 THEN\nPRINT 4\nENDIF",10,4,0,[],2),
        ("PRINT 3\nWHILE 65536\nWEND",10,3,0,[],2),
        ("IF 1<2<3 THEN\nENDIF",10,2,0,[],1),
        ("IF 1 THEN\nPRINT 2",20,2,0,[],1),
        ("WHILE 1\nPRINT 1",20,2,0,[],1),
        ("ELSE\nPRINT 1",20,2,0,[],1),
        ("ENDIF",20,2,0,[],1),("WEND",20,2,0,[],1),
        ("IF 1 THEN\nELSE\nELSE\nENDIF",20,2,0,[],3),
        ("IF 1 THEN\nWEND",20,2,0,[],2),
        ("WHILE 0\nENDIF",20,2,0,[],2),
        ("IF 1 THEN\nWHILE 0\nELSE\nWEND\nENDIF",20,2,0,[],3),
        ("EXIT 4\nWEND",20,2,0,[],2),
        ("IF 1\nENDIF",20,2,0,[],1),("IF THEN\nENDIF",20,2,0,[],1),
        ("IF 1THEN\nENDIF",20,2,0,[],1),("IF 1 THEN X\nENDIF",20,2,0,[],1),
        ("WHILE\nWEND",20,2,0,[],1),("IF 1 THEN\nELSE x\nENDIF",20,2,0,[],2),
        ("WHILE 0\nWEND x",20,2,0,[],2),("IF 1 THEN\nENDIF x",20,2,0,[],2),
        ("IF 0 THEN\nPRINT \x00\nENDIF",20,2,0,[],2),
        ("PRINT 1\rPRINT 2",20,2,0,[],1),(" "*129,20,2,0,[],1),
        (" "*2049,20,2,0,[],0),("PRINT 1",0,6,0,[],0),("PRINT 1",8193,6,0,[],0),
        ("\n"*256,256,1,0,[],0),("\n"*257,8192,6,0,[],257),
        ("IF 1 THEN\n"*32+"PRINT 1\n"+"ENDIF\n"*32,100,1,0,[1],0),
        ("IF 1 THEN\n"*33+"ENDIF\n"*33,100,6,0,[],33),
        ("PRINT 1\n"*65,100,6,0,[],65),
        ("IF 0 THEN\nBOGUS\nELSE\nPRINT 4\nENDIF",20,1,0,[4],0),
        ("EXIT 1\nBOGUS",1,1,1,[],0),
        ("I=2\nW=3\nE=4\nPRINT I+W+E",4,1,0,[9],0),
        ("A=1\nWHILE A\nA=0\nWEND\nPRINT A",8,1,0,[0],0),
        ("IF 1 THEN\nIF 0 THEN\nPRINT Z\nELSE\nPRINT 3\nENDIF\nELSE\nPRINT Z\nENDIF",20,1,0,[3],0),
        ("IF 0 THEN\nIF 1 THEN\nPRINT Z\nENDIF\nELSE\nPRINT 4\nENDIF",20,1,0,[4],0),
    ]
    r=random.Random(162027)
    for _ in range(50):
        a,b=r.randrange(8),r.randrange(1,8)
        m=r.randrange(1,5)
        s=f"A={a}\nWHILE A<{a+b}\nIF A<{a+m} THEN\nPRINT A+100\nELSE\nPRINT A*2\nENDIF\nA=A+1\nWEND\nEXIT A"
        out.append((s,150,1,a+b,[i+100 if i<a+m else i*2 for i in range(a,a+b)],0))
    return out

def expected_index(source):
    """Independent structural parser for record-level oracle on valid source."""
    if len(source)>2048:return None
    records=[];stack=[];start=0
    for raw in source.splitlines(keepends=True):
        line=raw.removesuffix("\n").removesuffix("\r")
        if raw.endswith("\r") or len(line)>128 or any(c!="\t" and not 32<=ord(c)<=126 for c in line):return None
        first=re.match(r"^[ \t]*([^ \t]+)",line)
        word=first.group(1).upper() if first else ""
        kind={"IF":1,"ELSE":2,"ENDIF":3,"WHILE":4,"WEND":5}.get(word,0)
        a=b=0
        if kind in (1,4):
            a=first.end()
            while a<len(line) and line[a] in " \t":a+=1
            if a==len(line):return None
            b=len(line)
            if kind==1:
                last=re.search(r"[ \t]THEN[ \t]*$",line,re.I)
                if last is None:return None
                b=last.start()+1
                if b-a<2:return None
        elif kind and line[first.end():].strip(" \t"):return None
        idx=len(records)
        if idx>=256:return None
        records.append([start,len(line),kind,a,b,0,idx+1])
        ptr=lambda i:2304+7*i
        if kind in (1,4):
            if len(stack)>=32:return None
            stack.append(idx)
        elif kind in (2,3,5):
            if not stack:return None
            top=stack.pop()
            if records[top][2] not in {2:(1,),3:(1,2),5:(4,)}[kind]:return None
            records[top][5]=ptr(idx+1)
            if kind==2:stack.append(idx)
            if kind==5:records[idx][5]=ptr(top)
        start+=len(raw)
    if stack:return None
    # splitlines splits on additional control characters; they were rejected above.
    return [word for record in records for word in record]
class GuardCPU(Hack):
    def read(self,a):
        a &= 32767
        assert (4096<=a<4276 or 4280<=a<=4301 or 4320<=a<4448 or
                4450<=a<=4475 or 4480<=a<=4500 or 4512<=a<4576 or
                4580<=a<=4595 or 4600<=a<=4672 or 256<=a<4096),("read",a,self.pc)
        return super().read(a)
    def write(self,a,v):
        a &= 32767
        assert (4096<=a<4276 or 4280<=a<=4301 or 4320<=a<4448 or
                4450<=a<=4475 or 4482<=a<=4500 or 4512<=a<4576 or
                4580<=a<=4595 or 4601<=a<=4672 or 2304<=a<4096),("write",a,self.pc)
        super().write(a,v)

def assembled(legacy=False,compact=False):
    src=["@BASIC_PROGRAM" if legacy else "@BASIC_CONTROL","0;JMP","(RETURN)","@RETURN","0;JMP"]
    for p in ([ROOT/"Software/os/native_basic_program.asm"] if legacy else [SRC,ROOT/"Software/os/native_basic_condition.asm"])+[ROOT/"Software/os/native_basic_line.asm",ROOT/"Software/os/native_basic_expr.asm"]:
        text=p.read_text()
        if compact and p==SRC:
            from atlas_basic_control_compact import compact_control
            text=compact_control(text)
        src+=text.splitlines()
    labels=first_pass(src);sym=labels.copy();rom=[int(w,2) for w in second_pass(src,sym)];assert sym==labels,(sym.keys()-labels.keys())
    return rom,labels

def main():
    p=argparse.ArgumentParser();p.add_argument("--rtl",action="store_true");p.add_argument("--legacy-red",action="store_true");p.add_argument("--compact",action="store_true");args=p.parse_args()
    rom,l=assembled(args.legacy_red,args.compact);m=GuardCPU();steps=0
    if args.compact:assert len(rom)<len(assembled()[0])-160
    for s,budget,status,ret,out,errline in fixtures():
        words=list(map(ord,s));m.ram[256:2304]=[0xdead]*2048;m.ram[256:256+min(2048,len(words))]=words[:2048]
        m.ram[4480:4486]=[l["RETURN"],len(words),0,99,99,99];m.ram[4600]=budget;m.pc=0
        for n in range(1500000):
            m.step(rom[m.pc])
            if m.pc==l["RETURN"]:break
        else:raise AssertionError(("timeout",s))
        steps+=n+1;got=m.ram[4482:4486]
        assert got==[status,ret,len(out),errline],(s[:100],budget,got,[status,ret,len(out),errline])
        assert m.ram[4512:4512+len(out)]==out,(s,out,m.ram[4512:4512+len(out)])
        assert m.ram[256:256+min(2048,len(words))]==words[:2048]
        assert m.ram[4600]==budget
        index=expected_index(s) if 1<=budget<=8192 else None
        if index is not None and not args.legacy_red:assert m.ram[2304:2304+len(index)]==index,(s,m.ram[2304:2304+len(index)],index)
    print(f"PASS native BASIC structured control {len(fixtures())} programs, {steps} actual Hack instruction steps, {len(rom)} ROM words")
    if args.rtl:
        tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)] if tool.exists() else [shutil.which("iverilog")]
        vm=[str(tool/"bin/vvp"),"-M",str(lib)] if tool.exists() else [shutil.which("vvp")]
        with tempfile.TemporaryDirectory() as td:
            t=Path(td);(t/"rom.hex").write_text("".join(f"{w:04x}\n" for w in rom+[0]*(32768-len(rom))))
            def words(a):return " ".join(f"{w:04x}" for w in a)+"\n"
            with (t/"vectors").open("w") as f:
                fixtures_=fixtures();f.write(f"{len(fixtures_)}\n")
                for s,budget,st,ret,out,err in fixtures_:
                    index=expected_index(s) if 1<=budget<=8192 else None
                    index=[] if index is None else index
                    f.write(f"{len(s)} {budget} {st} {ret} {len(out)} {err} {len(index)}\n"+words(list(map(ord,s[:2048])))+words(out)+words(index))
            subprocess.run(cc+["-g2012","-s","tb_native_basic_control","-o",str(t/"tb"),str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/tb_native_basic_control.sv")],check=True)
            subprocess.run(vm+[str(t/"tb"),f"+rom={t/'rom.hex'}",f"+fixture={t/'vectors'}",f"+return_pc={l['RETURN']}"],check=True,timeout=600)
if __name__=="__main__":main()
