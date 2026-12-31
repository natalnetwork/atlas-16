"""Map evidence gate tests; own synthetic fixture and optional actual R1 archive.

No Quartus scripts/HDL execution; input is data only. Synthetic PASS does
not represent a vendor synthesis.
"""
import argparse,io,tarfile,tempfile,zipfile
from pathlib import Path
from review_atlas_afsm_map_evidence import review
REV="atlas_afsm_map"; TOP="atlas_file_admin_board_top"
def sample(success=True):
    status="Successful" if success else "Failed"
    result="successful. 0 errors, 2 warnings" if success else "unsuccessful. 1 error, 2 warnings"
    kind="Info" if success else "Error"
    return {"QSYS-SHA256SUMS":b"abc  qsys\n","SOURCE-SHA256SUMS":b"def  rtl/file.sv\n",
            "map.exit-code":b"0\n" if success else b"3\n",
            "map.log":(("" if success else "Error (10170): synthetic error at atlas16_top.sv(38)\n")+f"{kind}: Quartus Prime Analysis & Synthesis was {result}\n").encode(),
            REV+".map.rpt":b"Analysis & Synthesis report\n",
            REV+".map.summary":(f"Analysis & Synthesis Status : {status} - time\nQuartus Prime Version : 25.1std.0 Build 1129 10/21/2025 SC Lite Edition\nRevision Name : {REV}\nTop-level Entity Name : {TOP}\nFamily : Cyclone V\nLogic utilization (in ALMs) : N/A until Partition Merge\nTotal registers : N/A until Partition Merge\nTotal block memory bits : N/A until Partition Merge\n").encode()}
def make_kit(path,rows):
    with zipfile.ZipFile(path,"w") as z:
        for name in ("QSYS-SHA256SUMS","SOURCE-SHA256SUMS"):z.writestr("Atlas16-AFSM-Map-R2/"+name,rows[name])
def make_evidence(path,rows):
    with tarfile.open(path,"w:gz") as t:
        for name,data in rows.items():
            f=tarfile.TarInfo("./"+name);f.size=len(data);t.addfile(f,io.BytesIO(data))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--actual",type=Path);p.add_argument("--kit",type=Path);p.add_argument("--actual-success",action="store_true");a=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);kit=d/"kit.zip";archive=d/"evidence.tar.gz"
        rows=sample();make_kit(kit,rows);make_evidence(archive,rows)
        good=review(archive,kit)
        assert good["map_success"] and good["resource_estimates"]["logic_alms"] is None and not good["physical_access_allowed"] and not good["fit_passed"]
        failed=sample(False);make_evidence(archive,failed)
        got=review(archive,kit);assert not got["map_success"] and got["error_count"]==1 and got["error_codes"]==[10170]
        count=0
        def reject(mut):
            nonlocal count
            make_evidence(archive,mut)
            try:review(archive,kit)
            except (ValueError,OSError,tarfile.TarError):count+=1
            else:raise AssertionError("accepted malformed evidence")
        reject(dict(rows,**{"map.exit-code":b"3\n"}))
        reject(dict(rows,**{"map.log":failed["map.log"]}))
        reject(dict(rows,**{"SOURCE-SHA256SUMS":b"changed manifest"}))
        reject(dict(rows,**{"QSYS-SHA256SUMS":b"wrong generated tree"}))
        reject(dict(rows,**{REV+".map.summary":rows[REV+".map.summary"].replace(TOP.encode(),b"other_top")}))
        reject(dict(rows,**{REV+".map.summary":rows[REV+".map.summary"].replace(b"25.1std",b"24.1std")}))
        reject(dict(rows,**{"../../secret":b"outside"}))
        reject(dict(rows,**{"map.log":rows["map.log"]+rows["map.log"]}))
        reject(dict(rows,**{"map.log":b"Error (10170): unexpected\n"+rows["map.log"]}))
        reject({k:v for k,v in rows.items() if k!=REV+".map.summary"})
        print("PASS synthetic Map result and",count,"malformed evidence cases rejected")
    if a.actual:
        assert a.kit
        result=review(a.actual,a.kit)
        if a.actual_success:
            assert result["map_success"] and result["error_count"]==0 and result["warning_count"]==205
            assert result["resource_estimates"]=={"logic_alms":None,"memory_bits":1924128,"registers":19278}
            print("PASS actual R2 Map: 0 errors, 205 warnings and exact provisional resource values")
        else:
            assert not result["map_success"] and result["error_count"]==3 and result["error_codes"]==[10170]
            print("PASS actual R1 evidence verified: 3 errors, no resource estimates")
if __name__=="__main__":main()
