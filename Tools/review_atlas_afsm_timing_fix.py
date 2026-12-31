#!/usr/bin/env python3
"""Read the fresh, exact timing-fix project reports without accessing hardware."""
import argparse,json,re,tarfile,zipfile
from pathlib import Path,PurePosixPath
from review_atlas_afsm_fit_evidence import sha,exit_code,review_rows,REV,TOP,require,field,REPORTS
from review_atlas_afsm_timing_paths import paths,REPORTS as PATH_REPORTS
from package_atlas_afsm_timing_fix import NAME
REQUIRED={"SOURCE-SHA256SUMS","QSYS-SHA256SUMS","map.exit-code","fit.exit-code","sta.exit-code","timing.exit-code","synth.log"}
ALLOWED=REQUIRED|REPORTS|{REV+".map.rpt","map.log","fit.log","sta.log","hps_sdram_p0_summary.csv","paths/timing.log"}|{"paths/"+n for n in PATH_REPORTS}
def get_rows(archive):
    require(archive.is_file() and archive.stat().st_size<=128_000_000,"oversize/missing archive")
    rows={};total=0
    with tarfile.open(archive,"r:gz") as t:
        for i,m in enumerate(t):
            require(i<=len(ALLOWED)+2,"too many members")
            n=PurePosixPath(m.name)
            require(not n.is_absolute() and ".." not in n.parts and not m.issym() and not m.islnk(),"unsafe archive member")
            if m.isdir():
                require(str(n) in (".","paths"),"unexpected directory");continue
            k=str(n);require(m.isfile() and k in ALLOWED and k not in rows,"unexpected/duplicate member")
            require(0<m.size<=120_000_000,"invalid member size");total+=m.size
            require(total<=256_000_000,"extraction budget exceeded")
            rows[k]=t.extractfile(m).read();require(len(rows[k])==m.size,"truncated member")
    require(REQUIRED<=set(rows),"missing required reports")
    return rows
def review(archive,kit):
    rows=get_rows(archive)
    with zipfile.ZipFile(kit) as z:
        prefixes={PurePosixPath(n).parts[0] for n in z.namelist()}
        require(len(prefixes)==1 and prefixes<= {NAME,"Atlas16-AFSM-TimingFix-R2","Atlas16-AFSM-TimingFix-R3","Atlas16-AFSM-TimingFix-R4","Atlas16-AFSM-TimingFix-R5","Atlas16-AFSM-TimingFix-R6","Atlas16-AFSM-TimingFix-R7","Atlas16-AFSM-TimingFix-R8"},"unknown kit")
        prefix=prefixes.pop()
        for n in ("SOURCE-SHA256SUMS","QSYS-SHA256SUMS"):
            require(rows[n]==z.read(prefix+"/"+n),"changed "+n)
    mc,fc,sc,tc=[exit_code(rows[n+".exit-code"],True) for n in ("map","fit","sta","timing")]
    require(mc is not None,"map not attempted")
    res={"map_exit_code":mc,"fit_exit_code":fc,"sta_exit_code":sc,"detail_exit_code":tc,"physical_access_allowed":False}
    if mc:
        require(fc is None and sc is None and tc is None,"later stage ran after failed map")
        return res
    require("map.log" in rows and REV+".map.summary" in rows and REV+".map.rpt" in rows,"missing map reports")
    log=rows["map.log"].decode("utf-8",errors="strict")
    require(len(re.findall(r"^Info: Quartus Prime Analysis & Synthesis was successful\. 0 errors?, \d+ warnings?\s*$",log,re.M))==1,"map success not proven")
    summary=rows[REV+".map.summary"].decode("utf-8",errors="strict")
    require(field(summary,"Analysis & Synthesis Status").startswith("Successful") and field(summary,"Revision Name")==REV and field(summary,"Top-level Entity Name")==TOP,"map summary mismatch")
    if fc is None:
        require(sc is None and tc is None,"later stages ran before Fit")
        return res
    if fc!=0:
        require(sc is None and tc is None,"later stages ran after failed Fit")
    if sc!=0:require(tc is None,"detail ran without successful STA")
    gate={"map_success":True,"physical_access_allowed":False,"local_evidence_sha256":{("output_files_AFSM_MAP/" if n.startswith(REV+".") else "")+n:sha(rows[n]) for n in ("SOURCE-SHA256SUMS","QSYS-SHA256SUMS",REV+".map.summary")}}
    res.update(review_rows(rows,gate))
    if prefix in {"Atlas16-AFSM-TimingFix-R5","Atlas16-AFSM-TimingFix-R6","Atlas16-AFSM-TimingFix-R7","Atlas16-AFSM-TimingFix-R8"} and res["fit_success"]:
        require(re.search(rb"; Fitter Initial Placement Seed\s*; 2\s*;",rows[REV+".fit.rpt"]) is not None,"wrong "+prefix.rsplit("-",1)[-1]+" actual fitting seed")
    if tc==0:
        require("paths/timing.log" in rows,"missing detail log")
        plog=rows["paths/timing.log"].decode("utf-8",errors="strict")
        require("ATLAS16 TARGETED REPORTS DONE" in plog,"missing detail completion")
        detail={}
        for temp,suffix in ((-40,"cold"),(100,"hot")):
            require(f"ATLAS16 CORNER slow 1100mV {temp}C" in plog,"wrong corner")
            for stem in ("sys","to_sys"):
                n=f"{stem}_{suffix}.rpt";require("paths/"+n in rows,"missing "+n)
                p=paths(rows["paths/"+n].decode("utf-8",errors="strict"),stem=="sys")
                require(len(p)<=(80 if stem=="sys" else 50),"excess detail paths")
                detail[n]={"worst_slack_ns":p[0]["slack_ns"],"negative_count":sum(x["slack_ns"]<0 for x in p),"paths":p}
        res["detail"]=detail
    return res
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("archive",type=Path);p.add_argument("kit",type=Path);a=p.parse_args()
    print(json.dumps(review(a.archive,a.kit),indent=2,sort_keys=True))
