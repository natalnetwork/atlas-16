#!/usr/bin/env python3
"""Read-only inventory of actual unconstrained ports and ignored HDL attributes.
Classification is a review queue, never a false-path waiver or board admission.
"""
import argparse,json,re,zipfile
from collections import Counter
from pathlib import Path,PurePosixPath
from review_atlas_afsm_fit_evidence import archive_rows,review,expected_pins,sha,require,REV
from package_atlas_afsm_timing_fix import OLD
FPGA={
 "GPIO_1_UART_RX":"async-serial-input",
 "GPIO_1_MIDI_RX":"async-serial-input",
 "HDMI_I2C_SCL":"open-drain-i2c",
 "HDMI_I2C_SDA":"open-drain-i2c",
 "SW[0]":"mode-switch-synchronizer",
 "KEY[0]":"reset-assertion-and-release",
 "GPIO_1_UART_TX":"registered-serial-output",
 **{f"LED[{i}]":"indicator-output" for i in range(8)},
}
JTAG={"altera_reserved_tdi","altera_reserved_tms","altera_reserved_tdo","altera_reserved_tck"}
def classify(port):
    if port in FPGA:return FPGA[port]
    if port in JTAG:return "dedicated-jtag-vendor-review"
    if port.startswith("HPS_") and port in expected_pins():return "hard-hps-peripheral-board-review"
    return "unclassified-review-required"
def report_tables(txt):
    rows={"input":[],"output":[],"clocks":[]};table=None;current=[]
    def finish():
        nonlocal table,current
        if table and current:rows[table].append(tuple(current))
        current=[];table=None
    for line in txt.splitlines():
        p=[x.strip() for x in line.split(";")[1:-1]] if line.startswith(";") else []
        if p in (["Input Port","Comment"],["Output Port","Comment"],["Target","Clock","Type","Status"]):
            finish();table={"Input Port":"input","Output Port":"output","Target":"clocks"}[p[0]];continue
        if not table:continue
        if not p:
            if current:finish()
            continue
        if len(p)==(4 if table=="clocks" else 2):current.append(tuple(p))
        elif current:finish()
    finish()
    out={}
    for t,sets in rows.items():
        require(bool(sets),"missing "+t+" status table")
        require(all(s==sets[0] for s in sets),"setup/hold or duplicate report mismatch "+t)
        if t=="clocks":
            out[t]=[{"target":p[0],"status":p[3],"category":classify(p[0])} for p in sets[0] if p[3]=="Unconstrained"]
        else:
            require(len({p[0] for p in sets[0]})==len(sets[0]),"duplicate port")
            out[t]=[{"port":p[0],"comment":p[1],"category":classify(p[0])} for p in sets[0]]
    return out
def verify_warnings(log,source_kit,source_manifest,qsys_manifest,qsys_root):
    # Check every declaration against source bytes, not report path strings.
    a={n:h for h,n in (ln.split("  ",1) for ln in source_manifest.decode().splitlines())}
    g={n:h for h,n in (ln.split("  ",1) for ln in qsys_manifest.decode().splitlines())}
    found=[]
    rx=re.compile(r'^Warning \(10335\): Unrecognized synthesis attribute "async_reg" at (.*?)\((\d+)\) File: ',re.M)
    with zipfile.ZipFile(source_kit) as z:
        for name,lineno in rx.findall(log):
            path=PurePosixPath(name);require(not path.is_absolute() and ".." not in path.parts and str(path)==name,"unsafe warning path")
            if name.startswith("qsys/"):
                rel=name[5:];require(rel in g,"unlisted Qsys source")
                root=qsys_root.resolve();p=root.joinpath(*PurePosixPath(rel).parts)
                require(not any(root.joinpath(*PurePosixPath(rel).parts[:i]).is_symlink() for i in range(1,len(PurePosixPath(rel).parts)+1)),"symlink source")
                data=p.read_bytes();require(sha(data)==g[rel],"changed Qsys source")
            else:
                require(name in a,"unlisted RTL source");data=z.read(OLD+"/"+name)
                require(sha(data)==a[name],"changed RTL source")
            lno=int(lineno);lines=data.decode("utf-8").splitlines()
            require(1<=lno<=len(lines) and "async_reg" in lines[lno-1],"warning not backed by declaration")
            declaration=lines[lno-1].strip()
            if declaration.endswith("*)") and lno<len(lines):declaration+=" "+lines[lno].strip()
            found.append({"source":name,"line":lno,"declaration":declaration})
    require(len(found)==len({(r["source"],r["line"]) for r in found}),"duplicate warning")
    return found
def inventory(fit_ev,fit_kit,map_log,map_kit,qsys_root):
    accepted=review(fit_ev,fit_kit);require(accepted["fit_success"] and accepted["timing_reports_available"],"no actual accepted fitted report")
    rows=archive_rows(fit_ev)
    tables=report_tables(rows[REV+".sta.rpt"].decode("utf-8"))
    counts={n:len(v) for n,v in tables.items()}
    for n,key in (("input","Unconstrained Input Ports"),("output","Unconstrained Output Ports"),("clocks","Unconstrained Clocks")):
        require(counts[n]==accepted["unconstrained_summary"][key]["setup"]==accepted["unconstrained_summary"][key]["hold"],"unconstrained summary mismatch")
    with zipfile.ZipFile(fit_kit) as z:
        gate=json.loads(z.read("Atlas16-AFSM-Fit/map-gate.json"))
    # The Map log must be the one used to bind the fitted project.
    log=map_log.read_bytes();require(sha(log)==gate["local_evidence_sha256"]["map.log"],"changed Map log")
    warnings=verify_warnings(log.decode("utf-8"),map_kit,rows["SOURCE-SHA256SUMS"],rows["QSYS-SHA256SUMS"],qsys_root)
    sta=rows[REV+".sta.rpt"].decode("utf-8")
    mtbf={"identified_chains":sorted({int(x) for x in re.findall(r"Number of Synchronizer Chains Found: (\d+)",sta)}),
          "shortest_chains":sorted({int(x) for x in re.findall(r"Shortest Synchronizer Chain: (\d+) Registers",sta)}),
          "not_calculated_due_to_missing_designated": "there are no specified synchronizers in the design" in sta,
          "not_calculated_due_to_timing": "design doesn't meet its timing requirements" in sta}
    return {"counts":counts,"classification":{n:dict(Counter(r["category"] for r in v)) for n,v in tables.items()},
            "tables":tables,"ignored_async_reg_warnings":warnings,"mtbf":mtbf,"physical_access_allowed":False,
            "timing_exception_allowed":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("fit_evidence","fit_kit","map_log","map_kit","qsys_root"):p.add_argument(n,type=Path)
    a=p.parse_args()
    print(json.dumps(inventory(a.fit_evidence,a.fit_kit,a.map_log,a.map_kit,a.qsys_root),indent=2,sort_keys=True))
