"""Actual synchronous CPU / bank window + delayed backend native app tests."""
from pathlib import Path
import tempfile,struct,shutil,subprocess,argparse
from atlas_app import AppMachine,encode,TEXT,GUI,BOTH,START,KEY,ACTION,MODE
from atlas_edit_app import editor_image
from test_atx3_banked import BankNative,LOCAL,STATE_BANKS,FRAME_BANKS,assembled
from test_atlas_basic_app import run_basic_cases,COUNTER,compile_app
from atlas_atx3_banked import source,ROOT,first_pass,second_pass
def main():
    parser=argparse.ArgumentParser();parser.add_argument("--sheet-only",action="store_true");parser.add_argument("--sheet-stage",action="store_true");parser.add_argument("--db-only",action="store_true");parser.add_argument("--db-query",action="store_true");args=parser.parse_args();assert sum((args.sheet_only,args.sheet_stage,args.db_only,args.db_query))<=1
    cc=[shutil.which("iverilog")];vm=[shutil.which("vvp")]
    tool=ROOT.parent/"toolchain/iverilog/usr"
    if tool.exists():
        libs=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(libs)]
        vm=[str(tool/"bin/vvp"),"-M",str(libs)]
    if not cc[0] or not vm[0]:raise SystemExit("Install Icarus Verilog")
    apps=[]
    class Recorded(BankNative):
        def __init__(self,rom,labels,image):
            super().__init__(rom,labels,image);self.image=image;self.events=[];apps.append(self)
        def record(self,kind,mode,value,want,inject=0):
            m=self.m;bank=m.ram[LOCAL["event"]+6]
            self.events.append(((kind,mode,value,want,m.ram[LOCAL["event"]+5],bank,m.ram[20],inject),
                tuple(m.banks[STATE_BANKS[bank]][:64+m.mem]),tuple(m.banks[FRAME_BANKS[bank]][:3764])))
        def event(self,kind,mode,value,expected,oracle=None):
            num=super().event(kind,mode,value,expected,oracle)
            self.record(kind,mode,value,expected);return num
    r,l=assembled()
    if args.db_query:
        from test_atlas_db_query import run_cases as run_query
        run_query(r,l,factory=Recorded)
    elif args.db_only:
        from test_atlas_db_app import run_cases as run_db
        run_db(r,l,factory=Recorded)
    elif args.sheet_stage:
        from test_atlas_sheet_stage import run_cases as run_stage
        run_stage(r,l,factory=Recorded,full=False)
    elif args.sheet_only:
        from test_atlas_sheet_app import run_cases as run_sheet
        run_sheet(r,l,factory=Recorded,full=False)
    else:
        run_basic_cases(r,l,factory=Recorded)
        raw=editor_image();n=Recorded(r,l,raw);a=AppMachine(raw,TEXT);n.event(START,TEXT,0,1,a)
        for c in "AB\nCD":
            a.key(ord(c));n.event(KEY,TEXT,ord(c),1,a)
        for key in (256,261,262,259):
            a.key(key);n.event(KEY,TEXT,key,1,a)
        a.switch(GUI);n.event(MODE,GUI,0,1,a);a.action(1);n.event(ACTION,GUI,1,1,a)
        n.m.ram[20]=1;n.event(MODE,TEXT,0,2);n.m.ram[20]=2
        a.switch(TEXT);n.event(MODE,TEXT,0,1,a)
        # Writer shares the editing core; unseeded event image exercises
        # actual bounded VM RTL with the distinct plain text presentation.
        raw=editor_image(writer=True);n=Recorded(r,l,raw);a=AppMachine(raw,TEXT);n.event(START,TEXT,0,1,a)
        for c in "Dear A,\nLetter":
            a.key(ord(c));n.event(KEY,TEXT,ord(c),1,a)
        for key in (256,261,262,259):
            a.key(key);n.event(KEY,TEXT,key,1,a)
        a.switch(GUI);n.event(MODE,GUI,0,1,a)
        a.action(1);n.event(ACTION,GUI,1,1,a)
        a.action(2);n.event(ACTION,GUI,2,1,a)
        a.key(8);n.event(KEY,GUI,8,1,a)
        a.switch(TEXT);n.event(MODE,TEXT,0,1,a)
        code=[(13,809)]+[(1,0)]*808+[(18,35),(18,39),(21,0)]
        code += [(1,0)]*(1015-len(code))+[(18,35),(18,39),(21,0)]
        raw=encode(code,BOTH,0,1015,2048,100);n=Recorded(r,l,raw);a=AppMachine(raw,TEXT)
        n.event(START,TEXT,0,1,a);a.switch(GUI);n.event(MODE,GUI,0,1,a)
        # Test physical-protocol fail-stop when third inactive-state write fails.
        raw=compile_app(COUNTER);n=Recorded(r,l,raw);a=AppMachine(raw,TEXT);n.event(START,TEXT,0,1,a)
        n.record(KEY,TEXT,43,0,inject=1)
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)
        src=["@143","A=M","0;JMP"]+source().splitlines()+["(INIT_BANK)","@17767","D=A","@BANK_CTRL","M=D","@RETURN","0;JMP","(RETURN)","@RETURN","0;JMP"]
        labels=first_pass(src);symbols=labels.copy();rom=[int(w,2) for w in second_pass(src,symbols)];assert labels==symbols
        (p/"rom.hex").write_text("".join(f"{w:04x}\n" for w in rom+[0]*(32768-len(rom))))
        def hexwords(data):return " ".join(f"{w:04x}" for w in data)+"\n"
        with (p/"vectors").open("w") as out:
            out.write(f"{len(apps)}\n")
            for a in apps:
                n=len(a.image)//2;out.write(f"{n} {a.m.mem} {len(a.events)}\n")
                out.write(hexwords(struct.unpack(f"<{n}H",a.image)))
                for hdr,state,frame in a.events:
                    out.write(" ".join(map(str,hdr))+"\n");out.write(hexwords(state));out.write(hexwords(frame))
        files=["hack_cpu.sv","hack_rom.sv","atlas_cpu_bank.sv","atlas_bank_window.sv","tb_atx3_banked.sv"]
        subprocess.run(cc+["-g2005-sv","-s","tb_atx3_banked","-o",str(p/"tb")]+[str(ROOT/"Hardware"/file) for file in files],check=True)
        subprocess.run(vm+[str(p/"tb"),f"+rom={p/'rom.hex'}",f"+fixture={p/'vectors'}",f"+return_pc={labels['RETURN']}",f"+load_pc={labels['ATX3_LOAD']}",f"+event_pc={labels['ATX3_EVENT']}",f"+init_pc={labels['INIT_BANK']}"],check=True,timeout=600)
if __name__=="__main__":main()
