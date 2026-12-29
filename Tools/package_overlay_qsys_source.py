#!/usr/bin/env python3
"""Deterministic, portable *source-only* Qsys/review handoff."""
import argparse,hashlib,tempfile,zipfile
from pathlib import Path
from prepare_overlay_qsys import derive

ROOT=Path(__file__).resolve().parents[1]
PREFIX='Atlas-16-Overlay-HPS-Source/'
REVIEW_FILES=(
 'Tools/prepare_overlay_qsys.py','Tools/prepare_hps_ddr.py','Tools/prepare_extended_hps.py',
 'Tools/verify_extended_hps.py','Tools/verify_hps_ddr_generated.py','Tools/review_overlay_qsys_files.py','Tools/test_overlay_qsys_r2_reference.py',
 'Spec/hps_extended_aperture.json',
 'Hardware/stage_a/hack_hps_sys.qsys','Hardware/stage_a/hack_hps_sys.sopcinfo',
 'Hardware/hps_extended/atlas_hps_avalon_agent.sv','Hardware/hps_extended/atlas_hps_avalon_agent_hw.tcl',
 'Hardware/hps_extended/atlas_hps_avalon_agent_pointer.sv','Hardware/hps_extended/atlas_hps_avalon_agent_pointer_hw.tcl',
 'Hardware/hps_extended/atlas_hps_ddr_guard_hw.tcl','Hardware/hps_extended/atlas_overlay_register_cdc_hw.tcl',
 'Hardware/atlas_hps_ddr_guard.sv','Hardware/atlas_hps_ddr_backend.sv',
 'Hardware/atlas_overlay_register_cdc.sv','Hardware/atlas_ne2000_cdc_mailbox.sv',
)
START=r"""ATLAS16 — M10-ROMBANK8 / QSYS-SOURCE
NOT GENERATED — NICHT PROGRAMMIEREN / NICHT FLASHEN
Dieses Paket ist ein separates Platform-Designer-Quellprofil.
Es enthält keine SOF/RBF, kein vollständiges Boardprojekt,
keine bestätigte physische ATB1-MMIO-Adresse und keinen
vertrauten Lease-Grant. Der alte DDR-/Pointer-Build bleibt unverändert.

OPTIONALE PRÜFUNG (nur am Linux-PC mit Quartus Lite, kein FPGA nötig)
KURZWEG: Im entpackten Verzeichnis einfach ausführen:
    python3 RUN-QSYS.py --generate
Das Skript prüft die Quell-Hashes, sucht qsys-generate, erstellt die
HDL und das Ergebnis-ZIP Atlas16-Overlay-Qsys-Evidence.zip (auch bei
einem Generierungsfehler). ZIP an Dot weitergeben. Bei abweichender
Installation: --qsys-generate /pfad/zum/qsys-generate. Ohne --generate
nur Vorprüfung. Mit --collect-only bestehende Ergebnisse sichern,
ohne Qsys erneut zu starten. Nichts wird programmiert oder geflasht.

MANUELLER ALTERNATIVWEG:
1. ZIP neu entpacken; im Terminal in Atlas-16-Overlay-HPS-Source wechseln.
   sha256sum -c SHA256SUMS.txt
   set -o pipefail
2. Die Quell- und IP-Dateien nicht verändern. Im neuen Verzeichnis:
   ~/altera_lite/25.1std/quartus/sopc_builder/bin/qsys-generate atlas_overlay_hps.qsys --synthesis=VERILOG --search-path="$PWD/ip/**/*,\$" 2>&1 | tee qsys-generate.log
   Falls Quartus an einem anderen Ort installiert ist, nur den Pfad anpassen.
3. Das Ergebnis prüfen (Python 3, keine zusätzlichen Bibliotheken):
   python3 review-tools/Tools/review_overlay_qsys_files.py . | tee overlay-generated-review.json
   Nur eine JSON-Antwort mit status=overlay_generated_review_only ist
   erwarteter Erfolg der strukturellen Prüfung. physical_access_allowed
   bleibt ausdrücklich false. Bei Fehler bitte nicht auf gut Glück
   ändern, sondern die Meldung und generierten Dateien zur Prüfung sichern.
4. Zum Review die neu entstandene SOPCINFO und den Ordner
   atlas_overlay_hps/synthesis samt Generierungslog aufbewahren.
   Keine Hardware-Verbindung, keinen Speicherzugriff, kein FPGA-Flash.

Die vorgeschlagene relative LW-Position im separaten Quellprofil
ist 0x40000, 256 Bytes (64 Wörter). Die bisherige Pointer-Mailbox
hat eine andere Position; deren historische Kandidatenadresse im
vorbestehenden JSON gehört NICHT zum neuen ATB1-Endpunkt.
Mindestens tatsächliche AXI/Avalon-Übertragung, Reset-/Drain-Nachweis,
Top-Level-Bindung, PLL/Pin-/TimeQuest-Prüfung und echte Boardabnahme
sind noch offen. Weitere Erläuterungen im beiliegenden technischen
Design-Dokument und Lehrbuch.
"""
def package(output:Path):
    if output.exists():raise FileExistsError(output)
    with tempfile.TemporaryDirectory(prefix='atlas-overlay-package-') as tmp:
        source=Path(tmp)/'source';derive(source)
        files={str(p.relative_to(source)):p.read_bytes() for p in source.rglob('*') if p.is_file()}
    for name in REVIEW_FILES:
        p=ROOT/name;assert p.is_file() and not p.is_symlink()
        files['review-tools/'+name]=p.read_bytes()
    files['START-HIER.txt']=START.encode()
    files['RUN-QSYS.py']=(ROOT/'Tools/run_overlay_qsys_evidence.py').read_bytes()
    files['atlas_overlay_hps_ingress_v1.md']=(ROOT/'Spec/atlas_overlay_hps_ingress_v1.md').read_bytes()
    files['SHA256SUMS.txt']=''.join(f'{hashlib.sha256(data).hexdigest()}  {name}\n' for name,data in sorted(files.items())).encode()
    output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,data in sorted(files.items()):
            i=zipfile.ZipInfo(PREFIX+name);i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,data)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None
        for name,data in files.items():assert z.read(PREFIX+name)==data
    print(f'PASS source-only Qsys package {len(files)} members, SHA256 {hashlib.sha256(output.read_bytes()).hexdigest()}')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);a=p.parse_args();package(a.output)
