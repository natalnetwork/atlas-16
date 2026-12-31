#!/usr/bin/env python3
"""Fresh review-only R3: isolate pure file write data from memory-read path."""
import argparse,hashlib,zipfile
from pathlib import Path,PurePosixPath
from review_atlas_afsm_timing_fix import review
ROOT=Path(__file__).resolve().parents[1]
OLD="Atlas16-AFSM-TimingFix-R2"
NAME="Atlas16-AFSM-TimingFix-R3"
DELTAS=("hack_cpu.sv","atlas16_top.sv")
def sha(b):return hashlib.sha256(b).hexdigest()
README="""ATLAS16 AFSM TIMINGFIX R3 – NUR ANALYSE / FIT / TIMEQUEST
ZIP entpacken, in Atlas16-AFSM-TimingFix-R3 wechseln und ausfuehren:
  bash refit.sh
Falls das bisherige TimingFix-R2-Projekt woanders liegt:
  bash refit.sh /pfad/zu/Atlas16-AFSM-TimingFix-R2/qsys

R2-Fit: 13.640 ALMs, Setup -1,354 ns (50 MHz).
R3 entkoppelt den AFSB-Schreibdatenpfad von den Speicherlesedaten:
Nur fuer reine Schreibinstruktionen wird dasselbe ALU-Ergebnis aus
A und D separat berechnet. Der vorhandene CPU- und Zugriffsschutz
bleibt unveraendert. Keine zusaetzlichen CPU-Zyklen oder Ausnahmen.
Qsys, Pins, Takt und SDC bleiben byteidentisch zu R2.
Generierte Qsys-Dateien werden nach SHA256-Pruefung kopiert.
Kein FPGA-Anschluss noetig, kein Assembler/Programmer/Flash.
Bitte Atlas16-AFSM-TimingFix-R3-Evidence.tar.gz zurueckschicken.
Das ist weiterhin ein Pruefstand, keine Freigabe zur Hardwarebenutzung.
"""
def package(source,evidence,out):
    if sha(source.read_bytes())!="800dc9544e8fab44f40c6c1cf58e3f0fa7e8146f989d8b8e7fd8bb49554cfae4":
        raise ValueError("not exact accepted R2 kit")
    result=review(evidence,source)
    if not result["fit_success"] or not result["timing_reports_available"] or result["reported_timing_nonnegative"]:
        raise ValueError("not the known unsuccessful R2 timing result")
    for n in ("sys_hot.rpt","sys_cold.rpt"):
        p=result["detail"][n]["paths"][0]
        if "atlas_hps_avalon_agent:implementation|saved_data" not in p["from"] or "capture_mem" not in p["to"]:
            raise ValueError("not the observed mailbox-to-capture critical path")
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
    for name in DELTAS:
        key="rtl/"+name;new=(ROOT/"Hardware"/name).read_bytes()
        assert new!=files[key] and b"pure_store_data" in new
        files[key]=new
    files["START-HIER.txt"]=README.encode()
    files["refit.sh"]=files["refit.sh"].replace(b"Atlas16-AFSM-TimingFix-R1/qsys",b"Atlas16-AFSM-TimingFix-R2/qsys").replace(b"Atlas16-AFSM-TimingFix-R2-Evidence.tar.gz",b"Atlas16-AFSM-TimingFix-R3-Evidence.tar.gz")
    for n,b in files.items():
        if n not in {"rtl/"+x for x in DELTAS}|{"START-HIER.txt","refit.sh"}:assert sha(b)==expected[n]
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
