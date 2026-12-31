"""Repeat the actual system-top file-aperture acceptance and mutations."""
import argparse,json,re,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CASES={
 "trusted":[], "untrusted":["--trust","0"],"disabled":["--enable","0"],
 "stale-trust":["--stale","1"],"collision":["--bad","1"],"wrong-owner":["--owner","8"],
 "owner-drop":["--revoke","1"],"hps-drop":["--revoke","2"],"cpu-reset":["--revoke","3"],
 "fast-hps":["--h-half","3"],"slow-hps":["--h-half","13"],
}
MUTATIONS={
 "trust":("FILE_ROM_TRUSTED&&rom_qualified&&image_complete","image_complete",CASES["untrusted"],"owner derived"),
 "stale-trust":("FILE_ROM_TRUSTED&&rom_qualified&&image_complete","FILE_ROM_TRUSTED&&image_complete",CASES["stale-trust"],"owner derived"),
 "crc-grant":("FILE_OWNER_LIVE&&FILE_GRANT_ACTIVE","FILE_OWNER_LIVE",[],"masked until grant"),
 "owner-enable":("native_owner&&FILE_OWNER_ENABLED","native_owner",CASES["owner-drop"],"owner enable drop withdraws"),
 "bulk-read":("if (sel_file_bulk) per_rd_mux = file_bulk_rd;","if (sel_file_bulk) per_rd_mux = 16'd0;",[],"actual serial CRC32 through MMIO"),
 "echo-read":("if (sel_file_echo) per_rd_mux = file_echo_rd;","if (sel_file_echo) per_rd_mux = 16'd0;",[],"all grant reads"),
}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--verilator",type=Path,required=True)
    p.add_argument("--report",type=Path);a=p.parse_args()
    base=[sys.executable,str(ROOT/"Tools/test_atlas_file_top_candidate.py"),"--verilator",str(a.verilator.resolve())]
    report={"scope":"actual RTL top with test-only ROM/owner qualification; no board claim","cases":{},"mutations":{}}
    def run(args):
        return subprocess.run(base+args,capture_output=True,text=True,timeout=360)
    for name,args in CASES.items():
        r=run(args)
        match=re.search(r"PASS file top .*?([0-9]+) checks",r.stdout)
        assert r.returncode==0 and match,(name,r.stdout[-2000:],r.stderr[-2000:])
        report["cases"][name]=int(match[1]);print("PASS",name,match[1],flush=True)
    with tempfile.TemporaryDirectory() as td:
        src=(ROOT/"Hardware/atlas16_top.sv").read_text()
        for name,(before,after,args,want) in MUTATIONS.items():
            assert src.count(before)==1,name
            path=Path(td)/(name+".sv");path.write_text(src.replace(before,after,1))
            r=run(args+["--top-source",str(path)])
            assert r.returncode!=0 and "%Fatal" in r.stdout and want in r.stdout,(name,r.stdout[-2000:],r.stderr[-2000:])
            report["mutations"][name]=want;print("REJECT",name,want,flush=True)
    if a.report:a.report.write_text(json.dumps(report,indent=2)+"\n")
    print("PASS matrix",sum(report["cases"].values()),"checks,",len(report["mutations"]),"mutations")
if __name__=="__main__":main()
