#!/usr/bin/env python3
"""Real managed source owner and observer port; mutation and generic synthesis."""
import argparse,subprocess,tempfile,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];HW=ROOT/"Hardware";TOOL=ROOT.parent/"toolchain/iverilog/usr"
TOP="tb_ne2000_authority_view";VIEW=HW/"atlas_ne2000_authority_view.sv"
MUTANTS=[
    ("observer-fence","!rst&&!observer_fence&&observer_authorized","!rst&&observer_authorized"),
    ("observer-auth","!rst&&!observer_fence&&observer_authorized","!rst&&!observer_fence"),
    ("snapshot-overwrite","req_wdata==1&&!held_q","req_wdata==1"),
    ("sticky-invalid","if(changed)invalid_q<=1;","if(changed)invalid_q<=0;"),
    ("identity-change","source_tuple!=snapshot_q||source_active!=active_q","source_active!=active_q"),
    ("status-authorization","held_q&&active_q&&!invalid","held_q&&active_q"),
    ("stale-words","invalid?192'b0:snapshot_q","snapshot_q"),
    ("release-status","data_q<=status;error_q<=0;\n                            held_q<=0","data_q<=32'd3;error_q<=0;\n                            held_q<=0"),
    ("partial-word","req_byteenable==4'hf","1'b1"),
    ("overtake","allowed&&!reply_q","allowed"),
    ("malformed-source","source_authorized&&!malformed","source_authorized"),
    ("no-fence-clear","if(!allowed)begin","if(rst)begin"),
]
def run(path,work,good):
    lib=TOOL/"lib/x86_64-linux-gnu/ivl"
    cc=[str(TOOL/"bin/iverilog"),"-B",str(lib)] if (TOOL/"bin/iverilog").exists() else [shutil.which("iverilog") or "iverilog"]
    vm=[str(TOOL/"bin/vvp"),"-M",str(lib)] if (TOOL/"bin/vvp").exists() else [shutil.which("vvp") or "vvp"]
    out=work/"sim"
    subprocess.run([*cc,"-g2012","-s",TOP,"-o",str(out),str(HW/(TOP+".sv")),str(HW/"atlas_ne2000_service_authority.sv"),str(path)],check=True)
    r=subprocess.run([*vm,str(out)],capture_output=True,text=True,timeout=10)
    if good:assert r.returncode==0 and "PASS authority observation" in r.stdout,(r.stdout,r.stderr);print(r.stdout.strip())
    else:assert r.returncode!=0 and "check failed line" in r.stdout,(r.returncode,r.stdout,r.stderr)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--mutations",action="store_true");p.add_argument("--yosys");a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix="atlas-ne-view-") as tmp:
        w=Path(tmp);run(VIEW,w,True)
        if a.mutations:
            original=VIEW.read_text();m=w/VIEW.name
            for name,before,after in MUTANTS:
                assert original.count(before)==1,(name,before);m.write_text(original.replace(before,after,1));run(m,w,False);print("REJECT",name)
            print("PASS",len(MUTANTS),"view mutants rejected")
        if a.yosys:
            subprocess.run([a.yosys,"-Q","-T","-p",f"read_verilog -sv {VIEW}; hierarchy -check -top atlas_ne2000_authority_view; proc; opt; check -assert; scc -expect 0; stat"],check=True)
if __name__=="__main__":main()
