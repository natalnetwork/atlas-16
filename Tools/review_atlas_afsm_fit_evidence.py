#!/usr/bin/env python3
"""Read-only report review for AFSM Fitter and TimeQuest, *not* programming.

Bind exact packet to accepted Map gate and kit. Actual fit utilization
and timing are read from reports; STA process success alone never means
timing closure. Board/assembler/privileged access always withheld.
"""
import argparse,csv,hashlib,json,math,re,tarfile,zipfile
from pathlib import Path,PurePosixPath
from audit_hps_ddr_fit import pinrows,CORNERS,CHECKS,hps_rows_from_sta,hps_rows_from_csv
from review_atlas_afsm_map_evidence import REV,TOP,require,field
ROOT=Path(__file__).resolve().parents[1]
REPORTS={REV+"."+n for n in ("map.summary","fit.summary","fit.rpt","sta.summary","sta.rpt","pin")}
REQUIRED={"SOURCE-SHA256SUMS","QSYS-SHA256SUMS","map-gate.json","fit.log","fit.exit-code","sta.log","sta.exit-code",REV+".map.summary"}
ALLOWED=REQUIRED|REPORTS|{"hps_sdram_p0_summary.csv"}
def archive_rows(path):
    require(path.is_file() and path.stat().st_size<=128_000_000,"oversize/missing Fit evidence")
    out={};total=0
    with tarfile.open(path,"r:gz") as t:
        for i,m in enumerate(t):
            require(i<30,"too many evidence entries");n=PurePosixPath(m.name)
            require(not n.is_absolute() and ".." not in n.parts and not m.issym() and not m.islnk(),"unsafe member path/type")
            if m.isdir():
                require(str(n)==".","unexpected directory");continue
            require(m.isfile() and len(n.parts)==1 and n.name in ALLOWED and n.name not in out,"unexpected/duplicate evidence member")
            require(0<m.size<=120_000_000,"invalid member size");total+=m.size
            require(total<=256_000_000,"extraction budget exceeded")
            out[n.name]=t.extractfile(m).read()
            require(len(out[n.name])==m.size,"truncated archive member")
    require(REQUIRED<=set(out),"incomplete Fit evidence")
    return out
def expected_pins():
    ref=ROOT/"Hardware/stage_a/output_files/hack.pin"
    hps={n:(ball,d.casefold(),io.casefold()) for n,ball,d,io in pinrows(ref.read_text()) if n.startswith("HPS_")}
    with (ROOT/"Hardware/hps_ddr_board/full_board_fpga_pin_manifest.csv").open() as f:
        fpga={r["port"]:(r["pin"].removeprefix("PIN_"),"bidir" if r["direction"]=="inout" else r["direction"].casefold(),r["io_standard"].casefold()) for r in csv.DictReader(f)}
    require(len(hps)==120 and len(fpga)==52,"pin reference counts")
    out={**hps,**fpga};require(len(out)==172 and len({r[0] for r in out.values()})==172,"duplicate pin balls")
    return out
def pin_check(rows,rev=REV):
    if rev+".pin" not in rows:return 0,False,[],[]
    expect=expected_pins();actual={};unexpected=[]
    # Quartus reserves these four dedicated JTAG pins in the reference
    # DE10-Nano project. Never allow other unlisted I/O or changed JTAG pins.
    reserved={n:(ball,d.casefold(),io.casefold()) for n,ball,d,io in pinrows((ROOT/"Hardware/stage_a/output_files/hack.pin").read_text())
              if n in ("altera_reserved_tck","altera_reserved_tdi","altera_reserved_tdo","altera_reserved_tms")}
    require(len(reserved)==4,"missing reference JTAG pins");seen_reserved=set()
    for n,ball,d,io in pinrows(rows[rev+".pin"].decode("utf-8",errors="strict")):
        d=d.casefold();d="bidir" if d=="inout" else d
        if n in expect:
            require(n not in actual,"duplicate fitted pin "+n);actual[n]=(ball,d,io.casefold())
        elif n in reserved:
            require(n not in seen_reserved,"duplicate reserved pin "+n);seen_reserved.add(n)
            if reserved[n]!=(ball,d,io.casefold()):unexpected.append(n)
        elif d in ("input","output","bidir"):unexpected.append(n)
    mismatch=sorted(n for n,v in expect.items() if actual.get(n)!=v)
    return 172-len(mismatch),not mismatch and not unexpected,mismatch,sorted(unexpected)
def sha(b):return hashlib.sha256(b).hexdigest()
def exit_code(b,allow_not_run=False):
    s=b.decode("ascii").strip()
    if allow_not_run and s=="not-run":return None
    require(re.fullmatch(r"(?:0|[1-9][0-9]{0,2})",s) is not None and int(s)<=255,"invalid tool exit")
    return int(s)
def resource(raw):
    if raw in ("N/A","N/A until Partition Merge"):return None
    m=re.fullmatch(r"([0-9][0-9,]*)(?:\s*/\s*([0-9][0-9,]*)\s*\(\s*(?:<\s*)?[0-9.]+\s*%\s*\))?",raw)
    require(m is not None,"unknown Fit resource syntax "+raw)
    used=int(m[1].replace(",",""));total=int(m[2].replace(",","")) if m[2] else None
    require(total is None or total>0 and used<=total,"invalid resource total")
    return {"used":used,"total":total}
def review(archive:Path,kit:Path):
    rows=archive_rows(archive)
    with zipfile.ZipFile(kit) as z:
        gs=[n for n in z.namelist() if PurePosixPath(n).name=="map-gate.json"]
        require(len(gs)==1 and z.getinfo(gs[0]).file_size<100_000,"ambiguous kit gate")
        expected=z.read(gs[0]);require(rows["map-gate.json"]==expected,"Map gate mismatch")
        gate=json.loads(expected)
    return review_rows(rows,gate)

def review_rows(rows,gate,rev=REV,top=TOP,outdir="output_files_AFSM_MAP"):
    require(gate.get("map_success") is True and gate.get("physical_access_allowed") is False,"invalid Map gate")
    for n in ("SOURCE-SHA256SUMS","QSYS-SHA256SUMS",rev+".map.summary"):
        name=outdir+"/"+n if n.startswith(rev+".") else n
        require(sha(rows[n])==gate["local_evidence_sha256"][name],"evidence mismatch "+n)
    return analyze_fit_rows(rows,rev=rev,top=top)

def native45_clock_profile(sta_rpt):
    """Report-based clock inventory, no guessed vendor hierarchy names."""
    clocks={}
    for line in sta_rpt.splitlines():
        x=[v.strip() for v in line.split(";")]
        if len(x)<6 or x[2] not in ("Base","Generated"):continue
        n=x[1]
        if n not in ("board_ref","hdmi_fwd") and not (
            "PLL_OUTPUT_COUNTER|divclk" in n and ("system_pll" in n or "native_pixel" in n)
        ):continue
        require(n not in clocks,"ambiguous fitted clock "+n)
        try:clocks[n]=(x[2],float(x[3]))
        except ValueError:clocks[n]=(x[2],float("nan"))
    sysnames=[n for n in clocks if "system_pll" in n and n.endswith("PLL_OUTPUT_COUNTER|divclk")]
    pixnames=[n for n in clocks if "native_pixel" in n and n.endswith("PLL_OUTPUT_COUNTER|divclk")]
    ok=len(sysnames)==len(pixnames)==1 and sysnames[0]!=pixnames[0]
    domains=tuple(sysnames+pixnames)
    if ok:
        want={"board_ref":("Base",20.0),sysnames[0]:("Generated",1000/45),
              pixnames[0]:("Generated",1000/74.242424),"hdmi_fwd":("Generated",1000/74.242424)}
        ok=set(clocks)==set(want) and all(clocks[n][0]==kind and
            math.isfinite(clocks[n][1]) and abs(clocks[n][1]-period)<=0.002
            for n,(kind,period) in want.items())
    return ok,domains

def analyze_fit_rows(rows,rev=REV,top=TOP,native45=False):
    """Common tool-result parser after caller verifies exact input evidence."""
    fc=exit_code(rows["fit.exit-code"]);sc=exit_code(rows["sta.exit-code"],True)
    require((fc==0 and sc is not None) or (fc!=0 and sc is None),"Fitter/STA sequencing mismatch")
    fit_success=fc==0
    # Successful process status must agree with the tool's own completion
    # record, not just a user-supplied exit file or summary.
    def final_result(name,tool,success):
        log=rows[name].decode("utf-8",errors="strict")
        matches=re.findall(r"^(Info|Error): Quartus Prime "+re.escape(tool)+r" was (successful|unsuccessful)\.\s*(\d+) errors?,\s*(\d+) warnings?\s*$",log,re.M)
        if success or matches:
            require(len(matches)==1,"missing/ambiguous final "+tool+" status")
            kind,word,errors,warnings=matches[0]
            require((word=="successful")==success and (kind=="Info")==success and (int(errors)==0)==success,"inconsistent "+tool+" completion")
            return int(errors),int(warnings)
        return None,None # abnormal failure may have no final status
    fit_errors,fit_warnings=final_result("fit.log","Fitter",fit_success)
    sta_errors,sta_warnings=final_result("sta.log","Timing Analyzer",sc==0) if sc is not None else (None,None)
    summary=rows.get(rev+".fit.summary",b"").decode("utf-8",errors="strict")
    if summary:
        status=field(summary,"Fitter Status")
        require(status.startswith(("Successful","Failed")) and status.startswith("Successful")==fit_success,"inconsistent Fitter status")
        require(field(summary,"Revision Name")==rev and field(summary,"Top-level Entity Name")==top,"wrong Fitter source")
    res={}
    if fit_success:
        require(bool(summary) and rev+".fit.rpt" in rows,"missing successful Fitter reports")
        require(field(summary,"Device")=="5CSEBA6U23I7" and field(summary,"Timing Models")=="Final","wrong device/nonfinal timing models")
        require(field(summary,"Family")=="Cyclone V" and field(summary,"Quartus Prime Version").startswith("25.1std."),"wrong fit tool/family")
        for key,label in (("logic_alms","Logic utilization (in ALMs)"),("registers","Total registers"),("pins","Total pins"),("memory_bits","Total block memory bits"),("dsp_blocks","Total DSP Blocks")):
            res[key]=resource(field(summary,label))
        for key,label in (("ram_blocks","Total RAM Blocks"),("plls","Total PLLs"),("dlls","Total DLLs")):
            if re.search(r"^"+re.escape(label)+r"\s*:",summary,re.M):res[key]=resource(field(summary,label))
    matches,pins_ok,mismatch,unexpected=pin_check(rows,rev) if fit_success else (0,False,[],[])
    sta_reports=fit_success and sc==0 and rev+".sta.summary" in rows and rev+".sta.rpt" in rows
    timing_values={};required={(c,k,n) for c in CORNERS for k,domains in (
        ("Setup",("sys_clk","clk_25","hdmi_fwd")),("Hold",("sys_clk","clk_25","hdmi_fwd")),("Recovery",("sys_clk","clk_25")),
        ("Removal",("sys_clk","clk_25")),("Minimum Pulse Width",("sys_clk","clk_25"))) for n in domains}
    timing_complete=False;clock_ok=False;hps_complete=False;hps_negative=[];negative=[];invalid=[];fmax={};unconstrained={}
    if sta_reports:
        t=rows[rev+".sta.summary"].decode("utf-8",errors="strict")
        found=re.findall(r"^Type\s*:\s*(.*?) Model (Setup|Hold|Recovery|Removal|Minimum Pulse Width) '([^']+)'\s*\nSlack\s*:\s*(\S+)\s*\nTNS\s*:\s*(\S+)",t,re.M)
        for corner,kind,domain,slack,tns in found:
            key=(corner,kind,domain)
            require(key not in timing_values,"duplicate STA summary row")
            try:
                x,y=float(slack),float(tns)
                if not math.isfinite(x) or not math.isfinite(y):raise ValueError()
                timing_values[key]=(x,y)
                if x<0 or y!=0:negative.append({"corner":corner,"kind":kind,"domain":domain,"slack_ns":x,"tns_ns":y})
            except ValueError:invalid.append(key)
        sta_rpt=rows[rev+".sta.rpt"].decode("utf-8",errors="strict")
        clock_domains=("sys_clk","clk_25","hdmi_fwd")
        if native45:
            clock_ok,fabric_domains=native45_clock_profile(sta_rpt)
            clock_domains=(*fabric_domains,"hdmi_fwd")
            required={(c,k,n) for c in CORNERS for k,domains in (
                ("Setup",clock_domains),("Hold",clock_domains),
                ("Recovery",fabric_domains),("Removal",fabric_domains),
                ("Minimum Pulse Width",fabric_domains)) for n in domains}
        timing_complete=len(found)==len(re.findall(r"^Type\s*:",t,re.M)) and required<=set(timing_values) and not invalid and (not native45 or clock_ok)
        clock_rows={}
        for line in sta_rpt.splitlines():
            x=[r.strip() for r in line.split(";")]
            if len(x)<6 or x[1] not in ("sys_clk","clk_25","hdmi_fwd") or x[2] not in ("Base","Generated"):continue
            require(x[1] not in clock_rows,"ambiguous fitted clock "+x[1])
            try:clock_rows[x[1]]=(x[2],float(x[3]))
            except ValueError:pass
        if not native45:clock_ok=clock_rows=={"sys_clk":("Base",20.0),"clk_25":("Generated",40.0),"hdmi_fwd":("Generated",40.0)}
        # Fmax is intra-clock only; not a substitute for complete STA.
        corner=None;unconstrained_panel=False
        for line in sta_rpt.splitlines():
            x=[r.strip() for r in line.split(";")]
            if len(x)==3:
                m=re.fullmatch(r"(.*?) Model Fmax Summary",x[1])
                if m:corner=m[1];unconstrained_panel=False
                elif x[1]=="Unconstrained Paths Summary":unconstrained_panel=True;corner=None
                elif x[1].endswith("Summary"):corner=None;unconstrained_panel=False
            if len(x) in (5,6) and corner and x[3] in clock_domains:
                m=re.fullmatch(r"([0-9.]+) MHz",x[1])
                if m:
                    k=corner+"/"+x[3];require(k not in fmax,"duplicate Fmax row");fmax[k]=float(m[1])
            if len(x)==5 and unconstrained_panel and x[1] in ("Illegal Clocks","Unconstrained Clocks","Unconstrained Input Ports","Unconstrained Input Port Paths","Unconstrained Output Ports","Unconstrained Output Port Paths"):
                require(x[1] not in unconstrained,"duplicate unconstrained row")
                unconstrained[x[1]]={"setup":int(x[2]),"hold":int(x[3])}
        hps=[]
        if "hps_sdram_p0_summary.csv" in rows:
            hps=hps_rows_from_csv(rows["hps_sdram_p0_summary.csv"].decode("utf-8",errors="strict"))
        native=hps_rows_from_sta(sta_rpt)
        if native and hps:require(sorted(hps)==sorted(native),"conflicting HPS timing sources")
        if native:hps=native
        hpskeys=set()
        for path,setup,hold in hps:
            m=re.fullmatch(r"(.*?) \((.*?) Model\)",path)
            if not m:continue
            kind,corner=m.groups();key=(corner,kind);require(key not in hpskeys,"duplicate HPS timing row")
            try:
                s=float(setup);h=None if hold=="--" and kind=="Bus Turnaround Time" else float(hold)
                if not math.isfinite(s) or h is not None and not math.isfinite(h):continue
            except ValueError:continue
            hpskeys.add(key)
            if s<0 or h is not None and h<0:hps_negative.append(key)
        hps_complete=set(hpskeys)=={(c,k) for c in CORNERS for k in CHECKS}
    return {"fit_success":fit_success,"fit_exit_code":fc,"sta_exit_code":sc,"fit_errors":fit_errors,"fit_warnings":fit_warnings,"sta_errors":sta_errors,"sta_warnings":sta_warnings,"resource_use":res,
            "timing_reports_available":sta_reports,"timing_complete":timing_complete,
            "reported_timing_nonnegative":timing_complete and not negative,
            "negative_timing_count":len(negative),"negative_timing_rows":sorted(negative,key=lambda r:r["slack_ns"]),
            "worst_setup_slack_ns":min((v[0] for k,v in timing_values.items() if k[1]=="Setup"),default=None),
            "worst_hold_slack_ns":min((v[0] for k,v in timing_values.items() if k[1]=="Hold"),default=None),
            "clock_periods_match":clock_ok,"same_clock_fmax_MHz":fmax,"unconstrained_summary":unconstrained,"hps_margin_table_complete":hps_complete,"hps_negative_margin_count":len(hps_negative),
            "pin_matches":matches,"pins_match":pins_ok,"pin_mismatch":mismatch,"unexpected_active_pins":unexpected,
            "physical_access_allowed":False,"requires_independent_constrained_path_CDC_and_driver_review":True}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("archive",type=Path);p.add_argument("kit",type=Path);a=p.parse_args()
    print(json.dumps(review(a.archive,a.kit),indent=2,sort_keys=True))
if __name__=="__main__":main()
