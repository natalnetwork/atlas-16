#!/usr/bin/env python3
"""Fresh review-only R2: keep balanced exact owner equality separate from ordering."""
import argparse,hashlib,zipfile
from pathlib import Path,PurePosixPath
from review_atlas_afsm_timing_fix import review
ROOT=Path(__file__).resolve().parents[1]
OLD="Atlas16-AFSM-TimingFix-R1"
NAME="Atlas16-AFSM-TimingFix-R2"
DELTAS=("atlas_file_board_authority.sv","atlas_file_supervisor_mmio.sv")
def sha(b):return hashlib.sha256(b).hexdigest()
README="""ATLAS16 AFSM TIMINGFIX R2 – NUR ANALYSE / FIT / TIMEQUEST
ZIP entpacken, in Atlas16-AFSM-TimingFix-R2 wechseln und ausfuehren:
  bash refit.sh
Falls das bisherige TimingFix-R1-Projekt woanders liegt:
  bash refit.sh /pfad/zu/Atlas16-AFSM-TimingFix-R1/qsys

Voriger R1-Fit: 13.586 ALMs, Setup -0,928 ns (50 MHz).
R2 trennt den exakten 144-Bit-Besitzervergleich in 24 parallele
6-Bit-Vergleiche mit expliziten Quartus-Netzknoten. Kein Taktwechsel,
keine geaenderte Sicherheitsbedingung, kein zusaetzlicher CPU-Zyklus.
Qsys, Pins, Takt und SDC bleiben byteidentisch zu R1.
Generierte Qsys-Dateien werden nach SHA256-Pruefung kopiert.
Kein FPGA-Anschluss noetig, kein Assembler/Programmer/Flash.
Bitte Atlas16-AFSM-TimingFix-R2-Evidence.tar.gz zurueckschicken.
Das ist weiterhin ein Pruefstand, keine Freigabe zur Hardwarebenutzung.
"""
def package(source,evidence,out):
    if sha(source.read_bytes())!="b5e67e6574a2ebfe9c47bf0373fe4d8ec0c47775b8c87891ff38b67bca5544fe":
        raise ValueError("not exact accepted R1 kit")
    result=review(evidence,source)
    if not result["fit_success"] or not result["timing_reports_available"] or result["reported_timing_nonnegative"]:
        raise ValueError("not the known unsuccessful R1 timing result")
    for n in ("sys_hot.rpt","sys_cold.rpt"):
        p=result["detail"][n]["paths"][0]
        if "atlas_file_supervisor_mmio:authority_provider|last_lease" not in p["from"]:
            raise ValueError("not the observed owner critical path")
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
        assert new!=files[key] and b"owner_match_groups /* synthesis keep */" in new
        files[key]=new
    files["START-HIER.txt"]=README.encode()
    files["refit.sh"]=files["refit.sh"].replace(b"Atlas16-AFSM-Map-R2/qsys",b"Atlas16-AFSM-TimingFix-R1/qsys").replace(b"Atlas16-AFSM-TimingFix-Evidence.tar.gz",b"Atlas16-AFSM-TimingFix-R2-Evidence.tar.gz")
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
