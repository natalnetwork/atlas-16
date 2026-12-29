"""Counted loops on actual assembled Hack and real guarded CPU RTL."""
import argparse,random,subprocess,tempfile,shutil
from pathlib import Path
from test_atlas_native_basic_control import GuardCPU,fixtures as old_fixtures,expected_index
from atlas_atx3_banked import ROOT,first_pass,second_pass

def cases():
    rows=[
        ("FOR A=1 TO 3\nPRINT A\nNEXT A\nEXIT A",30,1,3,[1,2,3],0),
        ("for a = 5 to 1 step -2\nPRINT A\nnext a\nEXIT A",30,1,1,[5,3,1],0),
        ("FOR A=4 TO 2\nPRINT Z\nNEXT A\nEXIT A",10,1,4,[],0),
        ("FOR A=2 TO 4 STEP -1\nPRINT Z\nNEXT A\nEXIT A",10,1,2,[],0),
        ("FOR A=32766 TO 32767 STEP 2\nPRINT A\nNEXT A\nEXIT A",20,1,32766,[32766],0),
        ("FOR A=-32767 TO -32768 STEP -2\nPRINT A\nNEXT A\nEXIT A",20,1,-32767,[32769],0),
        ("FOR A=32767 TO 32767\nPRINT A\nNEXT A\nEXIT A",20,1,32767,[32767],0),
        ("FOR A=-32768 TO -32768 STEP -1\nPRINT A\nNEXT A\nEXIT A",20,1,-32768,[32768],0),
        ("FOR A=0 TO -32768 STEP -32768\nPRINT A\nNEXT A\nEXIT A",20,1,-32768,[0,32768],0),
        ("FOR A=-32768 TO 32767 STEP 32767\nPRINT A\nNEXT A\nEXIT A",20,1,32766,[32768,65535,32766],0),
        ("T=4\nS=2\nFOR A=0 TO T STEP S\nPRINT A\nT=0\nS=1\nNEXT A\nEXIT A",40,1,4,[0,2,4],0),
        ("FOR A=2 TO A+2 STEP A\nPRINT A\nNEXT A\nEXIT A",30,1,4,[2,4],0),
        ("FOR A=1 TO 2\nFOR B=2 TO 0 STEP -2\nPRINT A*10+B\nNEXT B\nNEXT A\nEXIT A",50,1,2,[12,10,22,20],0),
        ("I=0\nWHILE I<2\nFOR A=I TO I+1\nPRINT A\nNEXT A\nI=I+1\nWEND\nEXIT A",100,1,2,[0,1,1,2],0),
        ("IF 0 THEN\nFOR A=Z TO Z STEP Z\nPRINT A\nNEXT A\nENDIF\nPRINT 42",10,1,0,[42],0),
        ("FOR A=1 TO 5\nA=7\nNEXT A\nEXIT A",20,1,7,[],0),
        ("FOR A=1 TO 5\nPRINT A\nEXIT 7\nNEXT A",20,1,7,[1],0),
        ("PRINT 5\nFOR A=1 TO 3 STEP 0\nNEXT A",20,9,0,[],2),
        ("PRINT 5\nFOR A=1 TO Z\nNEXT A",20,4,0,[],2),
        ("FOR A=1 TO 3 STEP Z\nNEXT A",20,4,0,[],1),
        ("FOR A=1 TO 3\nNEXT B",30,2,0,[],2),
        ("FOR A=1 TO 3\nNEXT",30,2,0,[],2),
        ("FOR A=1 TO 3\nNEXT A X",30,2,0,[],2),
        ("NEXT A",30,2,0,[],1),
        ("FOR A=1 TO 3",30,2,0,[],1),
        ("WHILE 1\nNEXT A",30,2,0,[],2),
        ("FOR A=1 TO 3\nWEND",30,2,0,[],2),
        ("FOR AA=1 TO 3\nNEXT A",30,2,0,[],1),
        ("FOR A 1 TO 3\nNEXT A",30,2,0,[],1),
        ("FOR A=1\nNEXT A",30,2,0,[],1),
        ("FOR A= TO 2\nNEXT A",30,2,0,[],1),
        ("FOR A=1 TO\nNEXT A",30,2,0,[],1),
        ("FOR A=1 TO STEP 2\nNEXT A",30,2,0,[],1),
        ("FOR A=1 TO 3 STEP\nNEXT A",30,2,0,[],1),
        ("FOR A=1 TO 3 TO 4\nNEXT A",30,2,0,[],1),
        ("FOR A=1 TO 3 STEP 1 STEP 2\nNEXT A",30,2,0,[],1),
        ("IF 0 THEN\nFOR A=1\nNEXT A\nENDIF",30,2,0,[],2),
        ("FOR A=1 TO 5\nPRINT A\nNEXT A",3,7,0,[],2),
        ("FOR A=1 TO 75\nPRINT A\nNEXT A",200,6,0,[],2),
        ("FOR A = (1 + 2) TO (3 * 2) STEP 2\nPRINT A\nNEXT A\nEXIT A",20,1,5,[3,5],0),
        ("FOR A=12/4 TO 24/3 STEP 9/3\nPRINT A\nNEXT A\nEXIT A",30,1,6,[3,6],0),
        ("FOR A=1 TO 5 STEP 1/0\nNEXT A",20,8,0,[],1),
        ("FOR A=0 TO 0\n"*32+"PRINT 1\n"+"NEXT A\n"*32,200,1,0,[1],0),
        ("FOR A=0 TO 0\n"*33+"NEXT A\n"*33,200,6,0,[],33),
        ("\tFOR\tA\t=\t1\tTO\t2\tSTEP\t1\r\nPRINT A\r\nNEXT A\t",20,1,0,[1,2],0),
    ]
    rng=random.Random(1629)
    for _ in range(120):
        start=rng.randint(-32768,32767);step=rng.choice([-32768,-32767,-10000,-25,-2,-1,1,2,25,10000,32767])
        bound=max(-32768,min(32767,start+step*rng.randint(-2,8)))
        values=[]
        current=start
        if (step>0 and start<=bound) or (step<0 and start>=bound):
            while True:
                values.append(current&65535)
                nxt=current+step
                if not -32768<=nxt<=32767 or (step>0 and nxt>bound) or (step<0 and nxt<bound):break
                current=nxt
        assert len(values)<=9
        rows.append((f"FOR A={start} TO {bound} STEP {step}\nPRINT A\nNEXT A\nEXIT A",50,1,current,values,0))
    return [(s,b,st,ret&65535,out,line) for s,b,st,ret,out,line in rows]

class ForCPU(GuardCPU):
    def read(self,a):
        if 4673<=a<4688:return super(GuardCPU,self).read(a)
        return super().read(a)
    def write(self,a,v):
        if 4673<=a<4688:return super(GuardCPU,self).write(a,v)
        return super().write(a,v)

def assembled(enabled=True,text=False,arrays=False,strings=False,slices=False,string_compare=False,interactive_input=False,input_prompt=False,basic_mod=False,string_input=False,basic_val=False,basic_str=False,basic_concat=False,basic_chr=False):
    from atlas_basic_control_compact import compact_control
    if enabled:from atlas_basic_for import enable_for
    from atlas_basic_division import enable_division
    if text:from atlas_basic_print_text import enable_text_line,enable_text_control
    src=["@BASIC_CONTROL","0;JMP","(RETURN)","@RETURN","0;JMP"]
    if interactive_input:
        # Test-only caller at RETURN. Native core never uses command address 5850.
        src=["@BASIC_CONTROL","0;JMP","(RETURN)","@5850","D=M","@RETURN","D;JEQ",
             "@5850","M=0","@1","D=D-A","@BASIC_CONTROL_RESUME","D;JEQ",
             "D=D-1","@BASIC_CONTROL_CANCEL","D;JEQ","@BASIC_CONTROL_PARSE_INPUT","0;JMP"]
        if string_input:src[-2:]=["D=D-1","@BASIC_CONTROL_PARSE_INPUT","D;JEQ","@BASIC_CONTROL_RESUME_STRING","0;JMP"]

    for name in ("native_basic_control.asm","native_basic_condition.asm","native_basic_line.asm","native_basic_expr.asm"):
        code=(ROOT/"Software/os"/name).read_text()
        if name=="native_basic_control.asm":
            code=compact_control(code,for_loop=True) if enabled else compact_control(code)
            if enabled:code=enable_for(code)
            if text:code=enable_text_control(code)
        if name=="native_basic_expr.asm":code=enable_division(code)
        if name=="native_basic_line.asm" and text:code=enable_text_line(code)
        if arrays:
            from atlas_basic_arrays import enable_arrays_control,enable_arrays_expr,enable_arrays_line
            code={"native_basic_control.asm":enable_arrays_control,"native_basic_line.asm":enable_arrays_line,"native_basic_expr.asm":enable_arrays_expr}.get(name,lambda x:x)(code)
        if strings:
            from atlas_basic_strings import enable_strings_control,enable_strings_expr,enable_strings_line
            code={"native_basic_control.asm":enable_strings_control,"native_basic_line.asm":enable_strings_line,"native_basic_expr.asm":enable_strings_expr}.get(name,lambda x:x)(code)
        if slices:
            if not strings:raise ValueError("slices require strings")
            from atlas_basic_slices import enable_slices_expr,enable_slices_line
            code={"native_basic_expr.asm":enable_slices_expr,"native_basic_line.asm":enable_slices_line}.get(name,lambda x:x)(code)
        if string_compare:
            if not slices:raise ValueError("string comparison requires slice profile")
            from atlas_basic_string_compare import enable_string_compare
            if name=="native_basic_condition.asm":code=enable_string_compare(code)
        if interactive_input:
            if not string_compare:raise ValueError("interactive input requires string comparison profile")
            from atlas_basic_input import enable_input_line,enable_input_control,append_input_decimal
            code={"native_basic_control.asm":lambda x:append_input_decimal(enable_input_control(x)),"native_basic_line.asm":enable_input_line}.get(name,lambda x:x)(code)
        if input_prompt:
            if not interactive_input:raise ValueError("literal INPUT prompt requires interactive input")
            from atlas_basic_input_prompt import enable_prompt_line,enable_prompt_control
            code={"native_basic_control.asm":enable_prompt_control,"native_basic_line.asm":enable_prompt_line}.get(name,lambda x:x)(code)
        if basic_mod:
            if not input_prompt:raise ValueError("MOD requires literal INPUT candidate")
            from atlas_basic_mod import enable_mod
            if name=="native_basic_expr.asm":code=enable_mod(code)
        if string_input:
            if not basic_mod:raise ValueError("string INPUT requires MOD candidate")
            from atlas_basic_string_input import enable_string_input_line,enable_string_input_expr,enable_string_input_compare,enable_string_input_control
            code={"native_basic_control.asm":enable_string_input_control,"native_basic_line.asm":enable_string_input_line,"native_basic_expr.asm":enable_string_input_expr,"native_basic_condition.asm":enable_string_input_compare}.get(name,lambda x:x)(code)
        if basic_val:
            if not string_input:raise ValueError("VAL requires string INPUT")
            from atlas_basic_val import enable_val
            if name=="native_basic_expr.asm":code=enable_val(code)
        if basic_str:
            if not basic_val:raise ValueError("STR$ requires VAL candidate")
            from atlas_basic_str import enable_str
            if name=="native_basic_line.asm":code=enable_str(code)
        if basic_concat:
            if not basic_str:raise ValueError("concat requires STR$ candidate")
            from atlas_basic_concat import enable_concat_line,enable_concat_compare
            code={"native_basic_line.asm":enable_concat_line,"native_basic_condition.asm":enable_concat_compare}.get(name,lambda x:x)(code)
        if basic_chr:
            if not basic_concat:raise ValueError("CHR$ requires concat candidate")
            from atlas_basic_chr import enable_chr
            if name=="native_basic_line.asm":code=enable_chr(code)
        src+=code.splitlines()
    labels=first_pass(src);sym=labels.copy();rom=[int(w,2) for w in second_pass(src,sym)];assert sym==labels
    return rom,labels

def main():
    p=argparse.ArgumentParser();p.add_argument("--rtl",action="store_true");p.add_argument("--baseline",action="store_true");a=p.parse_args()
    rom,l=assembled(not a.baseline);m=ForCPU();steps=0
    rows=cases()+old_fixtures()
    for i,(s,budget,status,ret,out,errline) in enumerate(rows):
        words=list(map(ord,s));m.ram[256:2304]=[0xdead]*2048;m.ram[256:256+min(2048,len(words))]=words[:2048]
        m.ram[4480:4486]=[l["RETURN"],len(words),0,99,99,99];m.ram[4600]=budget;m.pc=0
        for n in range(1500000):
            m.step(rom[m.pc])
            if m.pc==l["RETURN"]:break
        else:raise AssertionError(("timeout",s))
        steps+=n+1;got=m.ram[4482:4486]
        assert got==[status,ret,len(out),errline],(i,s,budget,got,[status,ret,len(out),errline])
        assert m.ram[4512:4512+len(out)]==out,(s,out,m.ram[4512:4512+len(out)])
        assert m.ram[256:256+min(2048,len(words))]==words[:2048] and m.ram[4600]==budget
        index=expected_index(s) if i>=len(cases()) and 1<=budget<=8192 else None
        if index is not None:assert m.ram[2304:2304+len(index)]==index
    print(f"PASS native counted BASIC {len(rows)} programs, {steps} actual Hack instruction steps, {len(rom)} ROM words")
    if a.rtl:
        tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)] if tool.exists() else [shutil.which("iverilog")]
        vm=[str(tool/"bin/vvp"),"-M",str(lib)] if tool.exists() else [shutil.which("vvp")]
        with tempfile.TemporaryDirectory() as td:
            t=Path(td);(t/"rom.hex").write_text("".join(f"{w:04x}\n" for w in rom+[0]*(32768-len(rom))))
            def words(a):return " ".join(f"{w:04x}" for w in a)+"\n"
            with (t/"vectors").open("w") as f:
                f.write(f"{len(rows)}\n")
                for i,(s,b,st,ret,out,err) in enumerate(rows):
                    idx=expected_index(s) if i>=len(cases()) and 1<=b<=8192 else None
                    idx=idx or []
                    f.write(f"{len(s)} {b} {st} {ret} {len(out)} {err} {len(idx)}\n"+words(list(map(ord,s[:2048])))+words(out)+words(idx))
            subprocess.run(cc+["-g2012","-s","tb_native_basic_control","-Ptb_native_basic_control.FOR_TEST=1","-o",str(t/"tb"),str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/tb_native_basic_control.sv")],check=True)
            subprocess.run(vm+[str(t/"tb"),f"+rom={t/'rom.hex'}",f"+fixture={t/'vectors'}",f"+return_pc={l['RETURN']}"],check=True,timeout=600)
if __name__=="__main__":main()
