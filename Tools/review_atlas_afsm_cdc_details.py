#!/usr/bin/env python3
"""Read-only CDC inventory alongside exact fitted timing evidence.
Counts and chain membership are review evidence, not a timing waiver.
"""
import argparse,json,re,tarfile,zipfile
from collections import Counter
from pathlib import Path,PurePosixPath
from review_atlas_afsm_timing_fix import review,get_rows,REV
from review_atlas_afsm_fit_evidence import sha,require
from package_atlas_afsm_cdc_details import reviewed_qsf
from review_atlas_afsm_cdc_inventory import classify,report_tables
REPORTS={"cdc.log","cdc.exit-code","clock_setup.rpt","clock_hold.rpt","unconstrained.rpt","register_inventory.tsv"}|{f"mtbf_{m}_{c}.rpt" for m in ("slow","fast") for c in ("cold","hot")}
INTEGRATED={"SOURCE-SHA256SUMS","QSYS-SHA256SUMS","atlas_afsm_map.qsf","FIT-REPORT-SHA256SUMS"}
def archive_rows(path,integrated):
    require(path.is_file() and path.stat().st_size<=128_000_000,"oversize/missing CDC archive")
    rows={};total=0;expected=REPORTS|(INTEGRATED if integrated else {"map-gate.json"})
    with tarfile.open(path,"r:gz") as t:
        for i,m in enumerate(t):
            require(i<=len(expected)+1,"too many members")
            n=PurePosixPath(m.name)
            require(not n.is_absolute() and ".." not in n.parts and not m.issym() and not m.islnk(),"unsafe archive member")
            if m.isdir():require(str(n)==".","unexpected directory");continue
            k=str(n);require(m.isfile() and k in expected and k not in rows,"unexpected CDC member")
            require(0<m.size<=120_000_000,"invalid member size");total+=m.size
            require(total<=256_000_000,"CDC extraction budget exceeded")
            rows[k]=t.extractfile(m).read()
            require(len(rows[k])==m.size,"truncated CDC member")
    require(set(rows)==expected,"missing CDC member")
    return rows
def cols(l):return [x.strip() for x in l.split(";")[1:-1]] if l.startswith(";") else []
def path_tables(text,accepted):
    all_rows=[cols(l) for l in text.splitlines()]
    result={}
    for direction,header in (("input",["From","To","To Clocks"]),("output",["From","To","From Clocks"])):
        blocks=[]
        for i,p in enumerate(all_rows):
            if p==header:
                items=[]
                for q in all_rows[i+1:]:
                    if not q:
                        if items:break
                        continue
                    if len(q)!=3:break
                    items.append(tuple(q))
                blocks.append(items)
        require(len(blocks)==2 and blocks[0]==blocks[1],"CDC setup/hold path mismatch "+direction)
        prop="Unconstrained "+direction.capitalize()+" Port Paths"
        require(len(blocks[0])==accepted["unconstrained_summary"][prop]["setup"],"CDC path count mismatch")
        idx=0 if direction=="input" else 1
        counts=Counter(p[idx] for p in blocks[0]);by_category=Counter()
        for port,count in counts.items():by_category[classify(port)]+=count
        # Independently check all HPS paths are internal to the vendor
        # hard I/O hierarchy or between known HPS pins, not FPGA logic.
        other=[p for p in blocks[0] if p[idx].startswith("HPS_") and
               not (p[1-idx].startswith("atlas_file_admin_hps:hps_sys|") or p[1-idx].startswith("HPS_"))]
        result[direction]={"counts":dict(counts),"categories":dict(by_category),
            "hps_unexpected_paths":other,
            "fpga_paths":[p for p in blocks[0] if not p[idx].startswith(("HPS_","altera_reserved_"))]}
    return result
def mtbf(text):
    blocks=[];chain=None;registers=False
    for line in text.splitlines():
        p=cols(line)
        if p==["Chain Summary"]:
            chain={};blocks.append(chain);registers=False;continue
        if not chain is None and p:
            if len(p)==2 and p[0] in ("Source Node","Synchronization Node","Worst-Case MTBF (years)","Typical MTBF (years)","Included in Design MTBF"):
                chain[p[0]]=p[1]
            if len(p)==5 and p[0] in ("Method of Synchronizer Identification","Number of Synchronization Registers in Chain","Available Settling Time (ns)"):
                chain[p[0]]=p[1]
            if len(p)==5 and p[0]=="Synchronization Registers":
                chain["registers"]=[];registers=True;continue
            if registers and len(p)==5 and p[0]:
                chain["registers"].append(p[0])
        else:registers=False
    n=re.search(r"Number of Synchronizer Chains Found: (\d+)",text)
    require(n and int(n[1])==len(blocks),"MTBF chain count mismatch")
    for chain in blocks:
        require(len(chain.get("registers",[]))==int(chain["Number of Synchronization Registers in Chain"]),"MTBF register chain mismatch")
        require(chain["registers"][0]==chain["Synchronization Node"],"MTBF chain start mismatch")
    return {"count":len(blocks),"not_calculated": "The design MTBF is not calculated" in text,
            "chains":blocks}
def details(fit_ev,fit_kit,cdc_ev,cdc_kit=None):
    integrated=cdc_kit is None
    fit=review(fit_ev,fit_kit);require(fit["timing_complete"] and fit["fit_success"],"no complete fit")
    fitrows=get_rows(fit_ev);rows=archive_rows(cdc_ev,integrated)
    if integrated:
        with zipfile.ZipFile(fit_kit) as z:
            prefix={PurePosixPath(n).parts[0] for n in z.namelist()}.pop()
            qsf=z.read(prefix+"/"+REV+".qsf")
        for n in ("SOURCE-SHA256SUMS","QSYS-SHA256SUMS"):
            require(rows[n]==fitrows[n],"CDC manifest mismatch "+n)
        if qsf!=rows[REV+".qsf"]:reviewed_qsf(qsf,rows[REV+".qsf"])
        hashes={n:h for h,n in (ln.split("  ",1) for ln in rows["FIT-REPORT-SHA256SUMS"].decode().splitlines())}
        expect={REV+".fit.rpt",REV+".sta.rpt",REV+".fit.summary",REV+".sta.summary"}
        require(set(hashes)==expect and all(hashes[n]==sha(fitrows[n]) for n in expect),"CDC fit identity mismatch")
    else:
        with zipfile.ZipFile(cdc_kit) as z:
            prefix={PurePosixPath(n).parts[0] for n in z.namelist()}.pop()
            require(rows["map-gate.json"]==z.read(prefix+"/map-gate.json"),"CDC gate mismatch")
        gate=json.loads(rows["map-gate.json"])
        for n,h in gate["local_evidence_sha256"].items():
            require(sha(fitrows[n.removeprefix("output_files_AFSM_MAP/")])==h,"CDC prior report mismatch")
    require(rows["cdc.exit-code"]==b"0\n","CDC nonzero exit")
    log=rows["cdc.log"].decode()
    require("ATLAS16 CDC REPORTS DONE" in log and "Timing Analyzer was successful. 0 errors" in log,"CDC incomplete")
    inventory=rows["register_inventory.tsv"].decode().splitlines()
    require(inventory[0]=="register\ttype","register inventory format")
    names=[l.split("\t")[0] for l in inventory[1:]]
    require(len(names)==len(set(names)) and f"ATLAS16 REGISTER INVENTORY {len(names)}" in log,"register inventory mismatch")
    un=rows["unconstrained.rpt"].decode();tables=report_tables(un)
    summary={}
    for line in un.splitlines():
        p=cols(line)
        if len(p)==3 and p[0] in fit["unconstrained_summary"]:
            require(p[0] not in summary,"duplicate unconstrained property")
            summary[p[0]]={"setup":int(p[1]),"hold":int(p[2])}
    require(summary==fit["unconstrained_summary"],"CDC summary does not match timing fit")
    for n,key in (("input","Unconstrained Input Ports"),("output","Unconstrained Output Ports"),("clocks","Unconstrained Clocks")):
        require(len(tables[n])==fit["unconstrained_summary"][key]["setup"],"CDC port count mismatch")
    corners={}
    for m in ("slow","fast"):
        for c,temp in (("cold",-40),("hot",100)):
            require(f"ATLAS16 CDC CORNER {m} 1100mV {temp}C" in log,"missing CDC corner")
            k=f"{m}_{c}";corners[k]=mtbf(rows["mtbf_"+k+".rpt"].decode())
            for chain in corners[k]["chains"]:
                require(all(n in names for n in chain["registers"]),"chain missing fitted register")
    for n,title in (("clock_setup.rpt","Setup Transfers"),("clock_hold.rpt","Hold Transfers")):
        require(title in rows[n].decode(),"missing clock transfer table")
    return {"registers":len(names),"tables":tables,"paths":path_tables(un,fit),"corners":corners,
            "physical_access_allowed":False,"timing_exception_allowed":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("fit_evidence","fit_kit","cdc_evidence"):p.add_argument(n,type=Path)
    p.add_argument("--cdc-kit",type=Path);a=p.parse_args()
    print(json.dumps(details(a.fit_evidence,a.fit_kit,a.cdc_evidence,a.cdc_kit),indent=2,sort_keys=True))
