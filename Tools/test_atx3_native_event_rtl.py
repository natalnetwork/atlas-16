"""Generate exact independently checked native event fixtures, run real CPU RTL."""
from pathlib import Path
import tempfile,struct,shutil,subprocess,argparse
from test_atx3_native_event import ROOT,Native,assembled,run_cases,first_pass,second_pass,FRAME_BASES,FRAME_WORDS
from test_atx3_native_ui import run_ui_cases
def main():
    parser=argparse.ArgumentParser();parser.add_argument("--basic-only",action="store_true");parser.add_argument("--app-sheet-suite",action="store_true");parser.add_argument("--app-sheet-stage",action="store_true");parser.add_argument("--app-db",action="store_true");parser.add_argument("--app-db-query",action="store_true");parser.add_argument("--app-compact-formatter",action="store_true");parser.add_argument("--app-fast-formatter",action="store_true");parser.add_argument("--app-sheet-overflow-only",action="store_true");parser.add_argument("--strings-only",action="store_true");parser.add_argument("--app-slices-only",action="store_true");parser.add_argument("--app-conversion-only",action="store_true");parser.add_argument("--app-compare-only",action="store_true");parser.add_argument("--app-concat-only",action="store_true");parser.add_argument("--app-mod-only",action="store_true");parser.add_argument("--app-case-only",action="store_true");parser.add_argument("--verilator",type=Path);args=parser.parse_args()
    assert sum((args.basic_only,args.strings_only,args.app_slices_only,args.app_conversion_only,args.app_compare_only,args.app_concat_only,args.app_mod_only,args.app_case_only,args.app_sheet_suite,args.app_sheet_overflow_only,args.app_sheet_stage,args.app_db,args.app_compact_formatter,args.app_fast_formatter,args.app_db_query))<=1
    cc=[shutil.which("iverilog")];vm=[shutil.which("vvp")]
    tool=ROOT.parent/"toolchain/iverilog/usr"
    if tool.exists():
        libs=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(libs)]
        vm=[str(tool/"bin/vvp"),"-M",str(libs)]
    if not args.verilator and (not cc[0] or not vm[0]):raise SystemExit("Install Icarus Verilog or pass --verilator")
    apps=[]
    class Recorded(Native):
        def __init__(self,rom,labels,image):
            super().__init__(rom,labels,image)
            self.image=image;self.events=[];apps.append(self)
        def event(self,kind,mode,value,expected,oracle=None):
            num=super().event(kind,mode,value,expected,oracle)
            m=self.m;bank=m.ram[166];base=(8192,10304)[bank];fb=FRAME_BASES[bank]
            self.events.append(((kind,mode,value,expected,m.ram[165],bank),tuple(m.ram[base:base+64+m.mem]),tuple(m.ram[fb:fb+FRAME_WORDS])))
            return num
    if args.app_db_query:
        from test_atlas_db_app import run_cases as run_db
        from test_atlas_db_query import run_cases as run_query
        r,l=assembled();run_db(r,l,factory=Recorded,query=True);run_query(r,l,factory=Recorded)
    elif args.app_fast_formatter:
        from test_atlas_basic_app_fast_formatter import run_cases as run_fast_formatter
        run_fast_formatter(*assembled(),factory=Recorded,full=False)
    elif args.app_compact_formatter:
        from test_atlas_basic_app_compact_formatter import run_cases as run_formatter
        run_formatter(*assembled(),factory=Recorded,full=False)
    elif args.app_db:
        from test_atlas_db_app import run_cases as run_db
        run_db(*assembled(),factory=Recorded)
    elif args.app_sheet_stage:
        from test_atlas_sheet_stage import run_cases as run_stage
        run_stage(*assembled(),factory=Recorded)
    elif args.app_sheet_overflow_only:
        from test_atlas_sheet_app import overflow_cases
        overflow_cases(*assembled(),factory=Recorded)
    elif args.app_sheet_suite:
        from test_atlas_basic_app_compact_bounds import run_cases as run_compact
        from test_atlas_basic_app_shared_draw import run_cases as run_shared
        from test_atlas_sheet_app import run_cases as run_sheet
        r,l=assembled()
        run_compact(r,l,factory=Recorded);run_shared(r,l,factory=Recorded);run_sheet(r,l,factory=Recorded)
    elif args.app_case_only:
        from test_atlas_basic_app_case import run_cases as run_case
        run_case(*assembled(),factory=Recorded)
    elif args.app_mod_only:
        from test_atlas_basic_app_mod import run_cases as run_mod
        run_mod(*assembled(),factory=Recorded)
    elif args.app_concat_only:
        from test_atlas_basic_app_concat import run_cases as run_concat
        run_concat(*assembled(),factory=Recorded)
    elif args.app_compare_only:
        from test_atlas_basic_app_compare import run_cases as run_compare
        run_compare(*assembled(),factory=Recorded)
    elif args.app_conversion_only:
        from test_atlas_basic_app_conversion import run_cases as run_conversion
        run_conversion(*assembled(),factory=Recorded)
    elif args.app_slices_only:
        from test_atlas_basic_app_slices import run_cases as run_slices
        run_slices(*assembled(),factory=Recorded)
    elif args.strings_only:
        from test_atlas_basic_app_strings import run_cases as run_strings
        run_strings(*assembled(),factory=Recorded)
    elif args.basic_only:
        from test_atlas_basic_app import run_basic_cases
        run_basic_cases(*assembled(),factory=Recorded)
    else:
        run_cases(*assembled(),factory=Recorded)
        run_ui_cases(*assembled(),factory=Recorded)
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)
        src=["@143","A=M","0;JMP"]
        for file in ("atx3_load.asm","atx3_event.asm"):src+=(ROOT/"Software/os"/file).read_text().splitlines()
        src+=["(RETURN)","@RETURN","0;JMP"]
        labels=first_pass(src);rom=[int(w,2) for w in second_pass(src,labels.copy())]
        (p/"rom.hex").write_text("".join(f"{w:04x}\n" for w in rom+[0]*(32768-len(rom))))
        def hexwords(data):return " ".join(f"{w:04x}" for w in data)+"\n"
        with (p/"vectors").open("w") as out:
            out.write(f"{len(apps)}\n")
            for a in apps:
                n=len(a.image)//2
                out.write(f"{n} {a.m.mem} {len(a.events)}\n")
                out.write(hexwords(struct.unpack(f"<{n}H",a.image)))
                for hdr,state,frame in a.events:
                    out.write(" ".join(map(str,hdr))+"\n");out.write(hexwords(state));out.write(hexwords(frame))
        sources=[str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/tb_atx3_event.sv")]
        if args.verilator:
            subprocess.run([str(args.verilator.resolve()),"--binary","--timing","-Wno-fatal","--top-module","tb_atx3_event","--Mdir",str(p/"obj"),"-j","2",*sources],check=True,timeout=240)
            invocation=[str(p/"obj/Vtb_atx3_event")]
        else:
            subprocess.run(cc+["-g2005-sv","-s","tb_atx3_event","-o",str(p/"tb"),*sources],check=True)
            invocation=vm+[str(p/"tb")]
        subprocess.run(invocation+[f"+rom={p/'rom.hex'}",f"+fixture={p/'vectors'}",f"+return_pc={labels['RETURN']}",f"+load_pc={labels['ATX3_LOAD']}",f"+event_pc={labels['ATX3_EVENT']}"]+(["+run_limit=6000005"] if (args.app_slices_only or args.app_compare_only or args.app_concat_only or args.app_case_only) else []),check=True,timeout=600 if args.app_sheet_stage else 300)
if __name__=="__main__":main()
