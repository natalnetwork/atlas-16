#!/usr/bin/env python3
"""Build a fresh Quartus review-only profile from exact R2 plus four RTL deltas."""
import argparse,hashlib,zipfile
from pathlib import Path,PurePosixPath
from package_atlas_afsm_timing import TCL
ROOT=Path(__file__).resolve().parents[1]
NAME="Atlas16-AFSM-TimingFix-R1"
OLD="Atlas16-AFSM-Map-R2"
DELTAS=("rtc.sv","atlas_overlay_transport.sv","atlas_file_board_services.sv","atlas_file_board_authority.sv")
def sha(b):return hashlib.sha256(b).hexdigest()
SCRIPT=r'''#!/usr/bin/env bash
# Fresh source/Qsys, no assembler/Programmer; preserve all failed reports.
set -euo pipefail
cd "$(dirname "$0")"
qsys="${1:-$HOME/Downloads/Atlas16-AFSM-Map-R2/qsys}"
qroot="${QUARTUS_ROOTDIR:-$HOME/altera_lite/25.1std/quartus}"
export QUARTUS_MAP="${QUARTUS_MAP:-$qroot/bin/quartus_map}"
fit="${QUARTUS_FIT:-$qroot/bin/quartus_fit}"
sta="${QUARTUS_STA:-$qroot/bin/quartus_sta}"
for tool in "$QUARTUS_MAP" "$fit" "$sta"; do [[ -x "$tool" ]] || { echo "Werkzeug fehlt: $tool";exit 2; }; done
for p in qsys output_files_AFSM_MAP evidence fit.log sta.log review Atlas16-AFSM-TimingFix-Evidence.tar.gz; do
  [[ ! -e "$p" ]] || { echo "Bitte frisches entpacktes Projekt verwenden: $p";exit 2; }
done
mkdir review
set +e
bash synth.sh "$qsys" 2>&1 | tee review/synth.log
mrc=${PIPESTATUS[0]}
frc=not-run;src=not-run;trc=not-run
if [[ "$mrc" == 0 ]] && grep -q '^Analysis & Synthesis Status : Successful' output_files_AFSM_MAP/atlas_afsm_map.map.summary; then
  "$fit" --read_settings_files=on --write_settings_files=off atlas_afsm_map -c atlas_afsm_map 2>&1 | tee fit.log
  frc=${PIPESTATUS[0]}
  if [[ "$frc" == 0 ]] && grep -q '^Fitter Status : Successful' output_files_AFSM_MAP/atlas_afsm_map.fit.summary; then
    "$sta" atlas_afsm_map -c atlas_afsm_map 2>&1 | tee sta.log
    src=${PIPESTATUS[0]}
    if [[ "$src" == 0 ]]; then
      mkdir review/paths
      "$sta" -t "$PWD/paths.tcl" "$PWD/review/paths" 2>&1 | tee review/paths/timing.log
      trc=${PIPESTATUS[0]}
    fi
  fi
fi
set -e
printf '%s\n' "$mrc" > review/map.exit-code
printf '%s\n' "$frc" > review/fit.exit-code
printf '%s\n' "$src" > review/sta.exit-code
printf '%s\n' "$trc" > review/timing.exit-code
cp SOURCE-SHA256SUMS QSYS-SHA256SUMS review/
for f in map.log fit.log sta.log; do [[ ! -f "$f" ]] || cp -- "$f" review/; done
for f in atlas_afsm_map.map.summary atlas_afsm_map.map.rpt atlas_afsm_map.fit.summary atlas_afsm_map.fit.rpt atlas_afsm_map.sta.summary atlas_afsm_map.sta.rpt atlas_afsm_map.pin hps_sdram_p0_summary.csv; do
  [[ ! -f "output_files_AFSM_MAP/$f" ]] || cp -- "output_files_AFSM_MAP/$f" review/
done
tar -C review -czf Atlas16-AFSM-TimingFix-Evidence.tar.gz .
printf '\nMap: %s, Fit: %s, STA: %s, Detail: %s\nBitte Atlas16-AFSM-TimingFix-Evidence.tar.gz zurueckschicken, auch bei Fehlern. Kein Assembler oder Programmer.\n' "$mrc" "$frc" "$src" "$trc"
'''
README="""ATLAS16 AFSM TIMINGFIX R1 – NUR ANALYSE / FIT / TIMEQUEST
ZIP entpacken, in Atlas16-AFSM-TimingFix-R1 wechseln und ausfuehren:
  bash refit.sh
Falls das bisherige Map-R2-Projekt woanders liegt:
  bash refit.sh /pfad/zu/Atlas16-AFSM-Map-R2/qsys

Vier RTL-Dateien korrigiert: RTC ohne allgemeine Division;
ROM-Pin-Pruefung parallel zur bereits vorhandenen SHA-Registrierung.
Qsys, Pins, Takt (50 MHz) und SDC sind byteidentisch zum bisherigen R2.
Generierte Qsys-Dateien werden nach Pruefung ihrer SHA256-Werte kopiert.
Kein FPGA-Anschluss notwendig, kein Assembler/Programmer/Flash.
Bitte Atlas16-AFSM-TimingFix-Evidence.tar.gz zurueckschicken.
Das ist weiterhin ein Pruefstand, keine Freigabe zur Hardwarebenutzung.
"""
def package(source,out):
    if sha(source.read_bytes())!="e88d4824bcd3ed53d796ef1d0364b82d52849a12ddad4d35072d3bcb2ed23245":
        raise ValueError("not the exact accepted Map-R2 source kit")
    with zipfile.ZipFile(source) as z:
        files={}
        for n in z.namelist():
            p=PurePosixPath(n)
            if p.parts[0]!=OLD or p.is_absolute() or ".." in p.parts or n.endswith("/"):raise ValueError("unexpected path")
            key=str(PurePosixPath(*p.parts[1:]))
            if key in files:raise ValueError("duplicate")
            files[key]=z.read(n)
    manifest=files.pop("SOURCE-SHA256SUMS")
    expected={n:h for h,n in (line.split("  ",1) for line in manifest.decode().splitlines())}
    assert set(expected)==set(files) and all(sha(files[n])==h for n,h in expected.items())
    for name in DELTAS:
        key="rtl/"+name
        old=files[key]
        assert sha(old)==expected[key],f"base mismatch {key}"
        new=(ROOT/"Hardware"/name).read_bytes();assert new!=old,f"missing delta {key}"
        files[key]=new
    files["START-HIER.txt"]=README.encode()
    files["refit.sh"]=SCRIPT.encode()
    files["paths.tcl"]=TCL.encode()
    files["SOURCE-SHA256SUMS"]="".join(f"{sha(b)}  {n}\n" for n,b in sorted(files.items())).encode()
    assert files["atlas_afsm_map.sdc"] and sha(files["atlas_afsm_map.sdc"])==expected["atlas_afsm_map.sdc"]
    assert sha(files["QSYS-SHA256SUMS"])==expected["QSYS-SHA256SUMS"]
    assert sha(files["atlas_afsm_map.qsf"])==expected["atlas_afsm_map.qsf"]
    with zipfile.ZipFile(out,"x",zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(files.items()):z.writestr(NAME+"/"+n,b)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        for n,b in files.items():assert z.read(NAME+"/"+n)==b
    print(out,out.stat().st_size,sha(out.read_bytes()))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("output",type=Path);a=p.parse_args();package(a.source,a.output)
