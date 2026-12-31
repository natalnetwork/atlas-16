#!/usr/bin/env python3
"""Read-only AFSM Analysis & Synthesis evidence, bound to an exact kit.

Does not execute uploaded Tcl, HDL, shell scripts, or Quartus.
A successful Map is not a Fitter/timing pass or physical permission.
"""
import argparse,hashlib,json,re,tarfile,zipfile
from pathlib import Path,PurePosixPath
REV="atlas_afsm_map"; TOP="atlas_file_admin_board_top"
NAMES={"QSYS-SHA256SUMS","SOURCE-SHA256SUMS","map.exit-code","map.log",REV+".map.rpt",REV+".map.summary"}
FIELDS={"logic_alms":"Logic utilization (in ALMs)","registers":"Total registers","memory_bits":"Total block memory bits"}
def require(ok,msg):
    if not ok:raise ValueError(msg)
def get_evidence(path):
    require(path.is_file() and path.stat().st_size<=32_000_000,"oversize/missing evidence")
    out={};total=0
    with tarfile.open(path,"r:gz") as t:
        for i,m in enumerate(t):
            require(i<16,"too many archive members")
            name=PurePosixPath(m.name)
            require(not name.is_absolute() and ".." not in name.parts and not m.issym() and not m.islnk(),"unsafe archive path/type")
            if m.isdir():
                require(str(name)==".","unexpected archive directory");continue
            require(m.isfile() and len(name.parts)==1 and name.name in NAMES and name.name not in out,"unexpected/duplicate evidence member")
            require(0<m.size<=32_000_000,"invalid evidence member size");total+=m.size
            require(total<=64_000_000,"expanded evidence too large")
            data=t.extractfile(m).read()
            require(len(data)==m.size,"truncated archive member")
            out[name.name]=data
    require(set(out)==NAMES,"incomplete Map evidence")
    return out
def kit_manifests(path):
    require(path.is_file() and path.stat().st_size<=64_000_000,"oversize/missing kit")
    with zipfile.ZipFile(path) as z:
        result={}
        for n in ("SOURCE-SHA256SUMS","QSYS-SHA256SUMS"):
            hits=[i for i in z.infolist() if PurePosixPath(i.filename).name==n and not i.is_dir()]
            require(len(hits)==1 and 0<hits[0].file_size<1_000_000,"missing/ambiguous kit manifest "+n)
            result[n]=z.read(hits[0])
        return result
def field(text,key):
    vals=re.findall(r"^"+re.escape(key)+r"\s*:\s*(.*?)\s*$",text,re.M)
    require(len(vals)==1,"missing/ambiguous summary field "+key)
    return vals[0]
def number(raw):
    # Quartus Standard usually defers these totals to Partition Merge.
    if raw in ("N/A","N/A until Partition Merge"):return None
    m=re.fullmatch(r"([0-9][0-9,]*)(?:\s*/\s*([0-9][0-9,]*)\s*\([0-9.]+\s*%\))?",raw)
    require(m is not None,"unrecognized Map resource format")
    return int(m[1].replace(",",""))
def review(archive:Path,kit:Path):
    rows=get_evidence(archive)
    for n,data in kit_manifests(kit).items():require(rows[n]==data,"evidence does not match delivered "+n)
    exit_text=rows["map.exit-code"].decode("ascii").strip()
    require(re.fullmatch(r"(?:0|[1-9][0-9]{0,2})",exit_text) is not None and int(exit_text)<=255,"invalid Map exit status")
    exit_code=int(exit_text)
    summary=rows[REV+".map.summary"].decode("utf-8",errors="strict")
    status=field(summary,"Analysis & Synthesis Status")
    require(status.startswith(("Successful","Failed")),"unknown Map summary status")
    successful=status.startswith("Successful")
    require(successful==(exit_code==0),"Map exit and report status disagree")
    require(field(summary,"Quartus Prime Version").startswith("25.1std."),"unexpected Quartus version")
    require(field(summary,"Revision Name")==REV and field(summary,"Top-level Entity Name")==TOP and field(summary,"Family")=="Cyclone V","wrong Map revision/top/family")
    log=rows["map.log"].decode("utf-8",errors="strict")
    result=re.findall(r"^(Info|Error): Quartus Prime Analysis & Synthesis was (successful|unsuccessful)\.\s*(\d+) errors?,\s*(\d+) warnings?\s*$",log,re.M)
    require(len(result)==1,"missing/ambiguous final Map result")
    kind,word,errors,warnings=result[0];errors=int(errors);warnings=int(warnings)
    require((word=="successful") == successful and (kind=="Info")==successful and (errors==0)==successful,"Map summary and final log disagree")
    codes=[int(x) for x in re.findall(r"^Error \((\d+)\):",log,re.M)]
    require(len(codes)<=errors,"too many coded error lines")
    require(not successful or not codes,"successful Map contains error")
    rpt=rows[REV+".map.rpt"].decode("utf-8",errors="strict")
    require(rpt.startswith("Analysis & Synthesis report"),"unexpected Map report")
    # Provisional Map fields are never asserted as Fitter resource utilization.
    estimates={k:number(field(summary,v)) if successful else None for k,v in FIELDS.items()}
    detail={}
    if successful:
        # Distinguish the numeric *estimate* table from the summary's
        # N/A logic utilization and from future actual Fitter utilization.
        labels={"estimated_alms":"Estimate of Logic utilization (ALMs needed)",
                "combinational_aluts":"Combinational ALUT usage for logic",
                "dedicated_logic_registers":"Dedicated logic registers",
                "io_registers":"I/O registers","dsp_blocks":"Total DSP Blocks",
                "memory_bits":"Total block memory bits"}
        match=re.search(r"^; Analysis & Synthesis Resource Usage Summary\s*;\s*$",rpt,re.M)
        if match:
            start=match.end();end=rpt.find("\n\n",start)
            section=rpt[start:end if end!=-1 else len(rpt)]
            for k,v in labels.items():
                values=re.findall(r"^;\s*"+re.escape(v)+r"\s*;\s*([0-9,]+)\s*;\s*$",section,re.M)
                require(len(values)==1,"missing/ambiguous Map resource detail "+v)
                detail[k]=int(values[0].replace(",",""))
            if estimates["memory_bits"] is not None:require(detail["memory_bits"]==estimates["memory_bits"],"Map memory totals disagree")
            if estimates["registers"] is not None:require(detail["dedicated_logic_registers"]+detail["io_registers"]==estimates["registers"],"Map register totals disagree")
    return {"map_success":successful,"map_exit_code":exit_code,"error_count":errors,"warning_count":warnings,
            "error_codes":sorted(set(codes)),"resource_estimates":estimates,"map_report_estimates":detail,
            "revision":REV,"top":TOP,"family":"Cyclone V","source_manifest_sha256":hashlib.sha256(rows["SOURCE-SHA256SUMS"]).hexdigest(),
            "qsys_manifest_sha256":hashlib.sha256(rows["QSYS-SHA256SUMS"]).hexdigest(),
            "fit_passed":False,"physical_access_allowed":False,"timing_passed":False}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("archive",type=Path);p.add_argument("kit",type=Path);a=p.parse_args()
    print(json.dumps(review(a.archive,a.kit),indent=2,sort_keys=True))
if __name__=="__main__":main()
