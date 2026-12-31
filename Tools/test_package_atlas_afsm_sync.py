#!/usr/bin/env python3
"""Replay reviewed R6 timing/CDC and exact R7 assignment-only delta."""
import argparse,io,tarfile,zipfile,subprocess,tempfile
from pathlib import Path
from package_atlas_afsm_timing_fix_r7 import package,qsf_additions,NODES,NAME
from review_atlas_afsm_timing_fix import review
from review_atlas_afsm_cdc_details import details,archive_rows
def main():
    p=argparse.ArgumentParser()
    for n in ("r6","fit_evidence","cdc_evidence","cdc_kit"):p.add_argument(n,type=Path)
    a=p.parse_args()
    c=details(a.fit_evidence,a.r6,a.cdc_evidence,a.cdc_kit)
    assert c["registers"]==41923 and not c["paths"]["input"]["hps_unexpected_paths"] and not c["paths"]["output"]["hps_unexpected_paths"]
    assert c["paths"]["input"]["counts"]["KEY[0]"]==3
    assert sum(c["paths"]["input"]["categories"].values())==132
    assert all(v["count"]==5 and v["not_calculated"] for v in c["corners"].values())
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);out=d/"r7.zip";package(a.r6,a.fit_evidence,a.cdc_evidence,out)
        with zipfile.ZipFile(a.r6) as z,zipfile.ZipFile(out) as n:
            old={x.split("/",1)[1]:z.read(x) for x in z.namelist()}
            new={x.split("/",1)[1]:n.read(x) for x in n.namelist()}
            assert new.keys()-old.keys()=={"cdc.tcl"} and not old.keys()-new.keys()
            assert {k for k in old if old[k]!=new[k]}=={"SOURCE-SHA256SUMS","atlas_afsm_map.qsf","refit.sh","START-HIER.txt"}
            assert new["atlas_afsm_map.qsf"]==old["atlas_afsm_map.qsf"]+qsf_additions()
            script='proc set_global_assignment {args} {}\nproc set_instance_assignment {args} {if {[llength $args] != 5} {error "bad arguments"}; puts [lindex $args 4]}\n'
            proc=subprocess.run(["tclsh"],input=script+qsf_additions().decode(),text=True,capture_output=True,check=True)
            assert not proc.stderr and proc.stdout.splitlines()==[node for node,_ in NODES for _ in range(2)]
            assert b"CDC Exit-Code:" in new["refit.sh"] and b"FIT-REPORT-SHA256SUMS" in new["refit.sh"]
            n.extractall(d)
        root=d/NAME
        for f in ("synth.sh","refit.sh"):subprocess.run(["bash","-n",f],cwd=root,check=True)
        subprocess.run(["sha256sum","-c","SOURCE-SHA256SUMS"],cwd=root,check=True,stdout=subprocess.DEVNULL)
        try:review(a.fit_evidence,out)
        except ValueError as e:assert "changed SOURCE-SHA256SUMS" in str(e)
        else:raise AssertionError("R6 evidence accepted for R7")
        rows=archive_rows(a.cdc_evidence,False)
        for tag,field,change in (("bad-gate","map-gate.json",b"{}"),("bad-exit","cdc.exit-code",b"1\n"),("bad-count","unconstrained.rpt",rows["unconstrained.rpt"].replace(b"132",b"133",1)),("bad-mtbf","mtbf_slow_hot.rpt",rows["mtbf_slow_hot.rpt"].replace(b"Chains Found: 5",b"Chains Found: 6",1))):
            mutated=dict(rows);mutated[field]=change
            wrong=d/(tag+".tar.gz")
            with tarfile.open(wrong,"w:gz") as t:
                for n,data in mutated.items():
                    info=tarfile.TarInfo(n);info.size=len(data);t.addfile(info,io.BytesIO(data))
            try:details(a.fit_evidence,a.r6,wrong,a.cdc_kit)
            except ValueError:pass
            else:raise AssertionError("mutated CDC accepted "+tag)
            print("PASS rejected",tag)
        print("PASS R6 CDC exact path and register inventory, R7 exact QSF-only delta, no R6 evidence substitution")
if __name__=="__main__":main()
