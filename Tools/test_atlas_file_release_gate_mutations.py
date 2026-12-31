"""Actual native C service fixture must reject each bad drain-gate variant."""
import argparse,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--font",required=True,type=Path);p.add_argument("--iverilog-root",required=True,type=Path);a=p.parse_args()
    src=(ROOT/"Software/tools/atlas_file_hps_service.c").read_text()
    cases={
      "ignore-afsb-drain":("(a&UINT32_C(0x1f4))!=UINT32_C(0x70)||",""),
      "ignore-afge-drain":("||(g&UINT32_C(0x7f4))!=UINT32_C(0x70)",""),
      "ignore-unstable-status":("else if(a!=first_a||g!=first_g)return 0;","else {(void)first_a;(void)first_g;}"),
    }
    with tempfile.TemporaryDirectory() as td:
        for name,(before,after) in cases.items():
            assert src.count(before)==1
            q=Path(td)/(name+".c");q.write_text(src.replace(before,after,1))
            env=dict(os.environ,ATLAS_HPS_SERVICE_SOURCE=str(q))
            r=subprocess.run([sys.executable,str(ROOT/"Tools/test_atlas_file_hps_service.py"),"--font",str(a.font.resolve()),
                       "--iverilog-root",str(a.iverilog_root.resolve()),"--case","release-gate"],capture_output=True,text=True,timeout=240,env=env)
            assert r.returncode and "AssertionError" in r.stderr and "CalledProcessError" not in r.stderr,(name,r.stdout[-2000:],r.stderr[-3000:])
            print("REJECT",name,flush=True)
    print("PASS 3 compiling native drain-gate mutations rejected")
if __name__=="__main__":main()
