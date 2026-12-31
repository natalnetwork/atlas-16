#!/usr/bin/env python3
"""R6 exact archive delta, mutation rejection, and qualifier RTL test."""
import argparse,subprocess,tempfile,zipfile,os
from pathlib import Path
from package_atlas_afsm_timing_fix_r6 import package,NAME,qualify
from package_atlas_afsm_cdc_details import reviewed_qsf,QUARTUS_QSF_SUFFIX
from review_atlas_afsm_timing_fix import review
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser()
    for n in ("r5","fit_evidence","cdc_evidence"):p.add_argument(n,type=Path)
    p.add_argument("--iverilog",default="iverilog");p.add_argument("--vvp",default="vvp");p.add_argument("--ivl")
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);out=d/"r6.zip";package(a.r5,a.fit_evidence,a.cdc_evidence,out)
        with zipfile.ZipFile(a.r5) as z,zipfile.ZipFile(out) as n:
            old={x.split("/",1)[1]:z.read(x) for x in z.namelist()}
            new={x.split("/",1)[1]:n.read(x) for x in n.namelist()}
            assert new.keys()-old.keys()=={"rtl/atlas_board_key_reset.sv"} and not old.keys()-new.keys()
            assert {k for k in old if old[k]!=new[k]}=={"SOURCE-SHA256SUMS","atlas_afsm_map.qsf","rtl/atlas_file_admin_board_top.sv","refit.sh","START-HIER.txt"}
            assert new["rtl/atlas_file_admin_board_top.sv"]==qualify(old["rtl/atlas_file_admin_board_top.sv"])
            assert new["rtl/atlas_file_admin_board_top.sv"].count(b"KEY[0]")==1
            qsf=old["atlas_afsm_map.qsf"];assert new["atlas_afsm_map.qsf"]==qsf+b"set_global_assignment -name SYSTEMVERILOG_FILE rtl/atlas_board_key_reset.sv\n"
            observed=qsf+QUARTUS_QSF_SUFFIX;assert reviewed_qsf(qsf,observed)
            for wrong in [qsf,observed+b"\n",observed.replace(b"SEED 2",b"SEED 1"),observed.replace(b"25.1std.0",b"25.2std.0")]:
                try:reviewed_qsf(qsf,wrong)
                except ValueError:pass
                else:raise AssertionError("unreviewed QSF accepted")
            n.extractall(d)
        root=d/NAME
        for f in ("synth.sh","refit.sh"):subprocess.run(["bash","-n",f],cwd=root,check=True)
        subprocess.run(["sha256sum","-c","SOURCE-SHA256SUMS"],cwd=root,check=True,stdout=subprocess.DEVNULL)
        try:review(a.fit_evidence,out)
        except ValueError as e:assert "changed SOURCE-SHA256SUMS" in str(e)
        else:raise AssertionError("R5 timing evidence accepted for R6")
        cmd=[a.iverilog]+(["-B",a.ivl] if a.ivl else [])+["-g2012"]
        # Syntax/elaboration of exact packaged wrapper, intentionally
        # ignoring missing generated Qsys modules; not a fit claim.
        subprocess.run(cmd+["-i","-s","atlas_file_admin_board_top","-tnull"]+[str(f) for f in sorted((root/"rtl").glob("*.sv"))],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        s=new["rtl/atlas_board_key_reset.sv"].decode()
        for name,text in {"exact":s,"bypass":s.replace("~hold[2]","key_n"),"two-stage":s.replace("~hold[2]","~hold[1]"),"sync-only":s.replace(" or negedge key_n","")}.items():
            f=d/(name+".sv");f.write_text(text);v=d/(name+".vvp")
            subprocess.run(cmd+["-s","tb_atlas_board_key_reset","-o",str(v),str(f),str(ROOT/"Hardware/tb_atlas_board_key_reset.sv")],check=True)
            result=subprocess.run([a.vvp,str(v)],capture_output=True,text=True)
            assert (result.returncode==0)==(name=="exact"),result.stdout
            print(name,result.stdout.splitlines()[0])
        print("PASS exact R6 delta, no R5 evidence substitution, 4 QSF alterations rejected, 3 RTL mutations rejected")
if __name__=="__main__":main()
