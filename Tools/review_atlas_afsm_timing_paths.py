#!/usr/bin/env python3
"""Read only the exact targeted TimeQuest evidence. No physical admission."""
import argparse,json,math,tarfile,zipfile
from pathlib import Path,PurePosixPath
from collections import Counter
from review_atlas_afsm_map_evidence import require
from review_atlas_afsm_fit_evidence import exit_code
FILES={"map-gate.json","timing.log","timing.exit-code","sys_cold.rpt","sys_hot.rpt","to_sys_cold.rpt","to_sys_hot.rpt"}
REPORTS=FILES-{"map-gate.json","timing.log","timing.exit-code"}
def read_archive(path):
    out={};total=0
    require(path.is_file() and path.stat().st_size<=32_000_000,"oversize/missing timing archive")
    with tarfile.open(path,"r:gz") as t:
        for i,m in enumerate(t):
            require(i<=len(FILES),"too many archive members")
            n=PurePosixPath(m.name)
            require(not n.is_absolute() and ".." not in n.parts and not m.issym() and not m.islnk(),"unsafe member")
            if m.isdir():
                require(str(n)==".","unexpected directory");continue
            require(m.isfile() and len(n.parts)==1 and n.name in FILES and n.name not in out,"unexpected/duplicate member")
            require(0<m.size<=50_000_000,"invalid member size");total+=m.size
            require(total<=160_000_000,"expanded limit exceeded")
            out[n.name]=t.extractfile(m).read()
            require(len(out[n.name])==m.size,"truncated member")
    require({"map-gate.json","timing.log","timing.exit-code"}<=set(out),"missing required evidence")
    return out
def paths(txt,same):
    rows=[];active=False;headers=None
    for line in txt.splitlines():
        # Standard ASCII TimeQuest summary table. Other sections are ignored.
        parts=[x.strip() for x in line.split(";")]
        if len(parts)<3:
            if active and rows and not line.startswith("+"):active=False
            continue
        parts=parts[1:-1]
        if parts[:5]==["Slack","From Node","To Node","Launch Clock","Latch Clock"]:
            require(headers is None,"ambiguous summary")
            headers=parts;active=True;continue
        if not active:continue
        if len(parts)!=len(headers):
            if rows:active=False
            continue
        try:slack=float(parts[0])
        except ValueError:
            if rows:active=False
            continue
        require(math.isfinite(slack),"non-finite path slack")
        require(parts[4]=="sys_clk" and (not same or parts[3]=="sys_clk"),"wrong clock domain")
        require(all(parts[i] for i in (1,2,3,4)),"missing endpoint")
        r={"slack_ns":slack,"from":parts[1],"to":parts[2],"launch":parts[3],"latch":parts[4]}
        for key,label in (("data_delay_ns","Data Delay"),("clock_skew_ns","Clock Skew"),("relationship_ns","Relationship")):
            if label in headers:
                n=float(parts[headers.index(label)]);require(math.isfinite(n),"nonfinite path metric");r[key]=n
        rows.append(r);require(len(rows)<=80,"too many paths")
    require(bool(rows),"no readable targeted path summary")
    require(all(rows[i]["slack_ns"]<=rows[i+1]["slack_ns"]+0.001 for i in range(len(rows)-1)),"unsorted path slack")
    return rows
def review(archive,kit):
    rows=read_archive(archive)
    with zipfile.ZipFile(kit) as z:
        expected=z.read("Atlas16-AFSM-Timing/map-gate.json")
    require(rows["map-gate.json"]==expected,"not bound to accepted fitted project")
    rc=exit_code(rows["timing.exit-code"])
    log=rows["timing.log"].decode("utf-8",errors="strict")
    result={"exit_code":rc,"reports":{},"physical_access_allowed":False}
    if rc!=0:return result
    require(REPORTS<=set(rows),"missing detailed timing reports")
    require("ATLAS16 TARGETED REPORTS DONE" in log,"missing completion record")
    for temp,suffix in ((-40,"cold"),(100,"hot")):
        require(f"ATLAS16 CORNER slow 1100mV {temp}C" in log,"missing operating corner")
        for stem in ("sys","to_sys"):
            name=f"{stem}_{suffix}.rpt"
            txt=rows[name].decode("utf-8",errors="strict")
            p=paths(txt,stem=="sys")
            require(len(p)<=(80 if stem=="sys" else 50),"unexpected path count")
            result["reports"][name]={"paths":p,"worst_slack_ns":p[0]["slack_ns"],
                                     "negative_count":sum(x["slack_ns"]<0 for x in p)}
    return result
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("archive",type=Path);p.add_argument("kit",type=Path);a=p.parse_args()
    print(json.dumps(review(a.archive,a.kit),indent=2,sort_keys=True))
