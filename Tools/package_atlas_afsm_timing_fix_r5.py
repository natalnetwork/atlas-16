#!/usr/bin/env python3
"""R5: same exact R4 logic and constraints, different Fitter seed only."""
import argparse,hashlib,re,zipfile
from pathlib import Path,PurePosixPath
from review_atlas_afsm_timing_fix import review,get_rows
OLD="Atlas16-AFSM-TimingFix-R4"
NAME="Atlas16-AFSM-TimingFix-R5"
R4_SHA="58805f23f25b1dd96b3af07028934d6a0e653a2668d3b1782e90ef41246440c0"
def sha(b):return hashlib.sha256(b).hexdigest()
README="""ATLAS16 AFSM TIMINGFIX R5 – NUR ANALYSE / FIT / TIMEQUEST
ZIP entpacken, in Atlas16-AFSM-TimingFix-R5 wechseln:
  bash refit.sh
Falls das bisherige TimingFix-R4-Verzeichnis anders liegt:
  bash refit.sh /pfad/zu/Atlas16-AFSM-TimingFix-R4/qsys

R4: Fitter erfolgreich, heisser Worst Setup -0,101 ns, TNS -1,355 ns;
kalter sys_clk Setup positiv, 50 MHz fast erreicht. Der Fitter verwendet
nun Initial Placement Seed 2 statt Seed 1. Keine logische Aenderung:
RTL, Qsys, Pins, Takte, SDC und ROM bleiben byteidentisch zu R4.
Keine Clock-Ausnahme und keine Frequenzreduzierung. Keine Programmierung.
Der neue Fit wird vollstaendig nachgewiesen; erst nach allen
Timing-, CDC- und I/O-Pruefungen koennen wir weiter zur Board-Abnahme.

Bitte am Ende die Ergebnisdatei schicken, auch bei Fehlern:
  ~/Downloads/Atlas16-AFSM-TimingFix-R5/Atlas16-AFSM-TimingFix-R5-Evidence.tar.gz
Das Skript gibt den tatsaechlichen absoluten Pfad aus.
"""
END=r'''
result="$PWD/Atlas16-AFSM-TimingFix-R5-Evidence.tar.gz"
printf '\nQuartus-Stufen: Map %s, Fit %s, STA %s, Detail %s.\n' "$mrc" "$frc" "$src" "$trc"
if [[ "$mrc" == 0 && "$frc" == 0 && "$src" == 0 && "$trc" == 0 && -f review/atlas_afsm_map.sta.summary ]]; then
  awk '/^Slack[[:space:]]*:/ {count++; if($3+0 < 0) neg++} END {if(!count) print "Timing: keine auswertbaren Slack-Zeilen."; else printf "Timing: %d negative Slack-Zeilen von %d. Vollstaendige Pruefung folgt.\n",neg,count}' review/atlas_afsm_map.sta.summary
else
  echo "Timing: Quartus-Pruefung nicht vollstaendig erfolgreich."
fi
printf 'ERGEBNISDATEI: %s\nBitte genau diese Datei senden. Kein Assembler oder Programmer.\n' "$result"
'''
def package(source,evidence,out):
    if sha(source.read_bytes())!=R4_SHA:raise ValueError("not exact R4 kit")
    result=review(evidence,source)
    if not result["fit_success"] or not result["timing_reports_available"] or not result["timing_complete"] or result["reported_timing_nonnegative"]:
        raise ValueError("not observed R4 timing result")
    if result["worst_setup_slack_ns"]!=-0.101 or result["negative_timing_count"]!=1:
        raise ValueError("unexpected R4 timing values")
    p=result["detail"]["sys_hot.rpt"]["paths"][0]
    if "saved_addr[0]" not in p["from"] or "atlas_sector_transport:transport|host_seen" not in p["to"]:raise ValueError("unexpected critical path")
    assert re.search(rb"; Fitter Initial Placement Seed\s*; 1\s*;",get_rows(evidence)["atlas_afsm_map.fit.rpt"])
    files={}
    with zipfile.ZipFile(source) as z:
        for n in z.namelist():
            p=PurePosixPath(n)
            if p.parts[0]!=OLD or p.is_absolute() or ".." in p.parts or n.endswith("/"):raise ValueError("unexpected path")
            key=str(PurePosixPath(*p.parts[1:]))
            if key in files:raise ValueError("duplicate")
            files[key]=z.read(n)
    manifest=files.pop("SOURCE-SHA256SUMS")
    expected={n:h for h,n in (ln.split("  ",1) for ln in manifest.decode().splitlines())}
    assert set(expected)==set(files) and all(sha(files[n])==h for n,h in expected.items())
    qsf=files["atlas_afsm_map.qsf"]
    assert re.search(rb"(?im)^\s*set_global_assignment\s+-name\s+SEED\b",qsf) is None
    assert qsf.endswith(b"\n")
    files["atlas_afsm_map.qsf"]=qsf+b"set_global_assignment -name SEED 2\n"
    files["START-HIER.txt"]=README.encode()
    script=files["refit.sh"].replace(b"Atlas16-AFSM-TimingFix-R3/qsys",b"Atlas16-AFSM-TimingFix-R4/qsys").replace(b"Atlas16-AFSM-TimingFix-R4-Evidence.tar.gz",b"Atlas16-AFSM-TimingFix-R5-Evidence.tar.gz")
    # Keep every tool stage and evidence collection byte-identical.
    old=script.split(b"\nprintf '\\nMap:",1)
    assert len(old)==2
    files["refit.sh"]=old[0]+b"\n"+END.encode()
    for n,b in files.items():
        if n not in {"atlas_afsm_map.qsf","START-HIER.txt","refit.sh"}:assert sha(b)==expected[n]
    files["SOURCE-SHA256SUMS"]="".join(f"{sha(b)}  {n}\n" for n,b in sorted(files.items())).encode()
    with zipfile.ZipFile(out,"x",zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(files.items()):z.writestr(NAME+"/"+n,b)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        for n,b in files.items():assert z.read(NAME+"/"+n)==b
    print(out,out.stat().st_size,sha(out.read_bytes()))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("evidence",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();package(a.source,a.evidence,a.output)
