#!/usr/bin/env python3
"""Build a source-only Qsys generation/evidence package for Atlas16.
Does not invoke Quartus, fit, program, touch FPGA or access USB/DDR.
"""
import argparse,hashlib,shutil,tempfile,zipfile
from pathlib import Path
from prepare_file_document_board import derive,MODULE
README="""Atlas16 • Dokument-Speicherdienst (ADW1/AFSM v2) • Qsys-Quellenprüfung (keine FPGA-Programmierung)

Voraussetzung: Quartus Prime Lite 25.1 Standard mit Cyclone V.
Dieses Paket enthält nur die Platform-Designer-Quellen des HPS-Subsystems
und den dazugehörigen Board-Quellentwurf mit drei Schreibdienst-Freigaben.
Es ersetzt die geprüfte R8-Konfiguration nicht. Es enthält KEINE .sof, .rbf oder ein
programmierbares Quartus-Board-Projekt. Der DE10-Nano muss weder per USB
noch per Netzwerk angeschlossen sein. Eine angeschlossene SD-Karte oder
ein USB-Stick werden nicht benötigt und nicht verändert.

1. ZIP in ein neues Verzeichnis entpacken.
2. Terminal in diesem Verzeichnis öffnen und ausführen:
     bash generate.sh
   Das Skript verwendet standardmäßig:
     ~/altera_lite/25.1std/quartus/sopc_builder/bin/qsys-generate
   Ist dieser Pfad anders, die Variable QSYS_GENERATE auf den tatsächlichen
   Pfad setzen. Es wird nur die HDL-Erzeugung des Qsys-Subsystems gestartet.
3. Das Archiv Atlas16-Document-Qsys-Evidence.tar.gz befindet sich danach
   außerhalb des Verzeichnisses source. Bitte hier im Chat hochladen.
   Auch bei einem Generierungsfehler ist das Archiv mit dem Protokoll
   hilfreich. Es enthält nur die Projektquellen und die generierten
   Dateien aus source, keine persönlichen Systemdateien.
4. Nicht kompilieren, fitten oder programmieren. Erst nach unabhängiger
   Prüfung der tatsächlichen erzeugten Qsys-Netzliste und der HPS-
   Anbindung folgt ein eigenes Hardware-Testpaket.

Neue Dateien werden nicht über eine existierende Generierung geschrieben.
Wenn eine Wiederholung notwendig ist: ZIP erneut in einen neuen Ordner
entpacken. Keine alten Atlas16-Projekte oder Bootmedien löschen.
"""
SCRIPT=r"""#!/usr/bin/env bash
# Only source generation. No Quartus fitter, JTAG, MMIO or media access.
set -u -o pipefail
cd "$(dirname -- "$0")" || exit 1
archive="$PWD/Atlas16-Document-Qsys-Evidence.tar.gz"
if [[ -e "$archive" || -e source/atlas_file_document_hps || -e source/qsys-generate.log || -e source/atlas_file_document_hps.sopcinfo ]]; then
    echo "Bestehende Generierung vorhanden. Bitte ZIP erneut in einen neuen Ordner entpacken." >&2
    exit 2
fi
qsys="${QSYS_GENERATE:-$HOME/altera_lite/25.1std/quartus/sopc_builder/bin/qsys-generate}"
if [[ ! -x "$qsys" ]]; then
    echo "qsys-generate nicht gefunden: $qsys" >&2
    exit 2
fi
qsys="$(realpath -- "$qsys")" || exit 2
cd source || exit 2
sha256sum -c ../SOURCE-SHA256SUMS || exit 2
"$qsys" atlas_file_document_hps.qsys --synthesis=VERILOG --search-path="$PWD/ip/**/*,\$" 2>&1 | tee qsys-generate.log
codes=("${PIPESTATUS[@]}")
result=${codes[0]}
if [[ "${codes[1]}" != 0 ]]; then result=3; fi
printf '%s\n' "$result" > qsys-generate.exit-code
# Exclude symlinks entirely instead of following links outside the project.
if find . -type l -print -quit | grep -q .; then
    echo "Unerwarteter symbolischer Link im Projekt; bitte nur qsys-generate.log senden." >&2
    exit 3
fi
tar -czf "$archive" .
if [[ $? != 0 ]]; then
    echo "Archivierung fehlgeschlagen; bitte nur qsys-generate.log senden." >&2
    exit 3
fi
echo "Qsys Exit-Code: $result"
echo "Ergebnisarchiv: $archive"
exit "$result"
"""
def package(output:Path):
    output=output.absolute()
    if output.exists():raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="atlas-document-package-") as tmp:
        base=Path(tmp)/"Atlas16-Document-Qsys";base.mkdir();src=base/"source";derive(src)
        (base/"START-HIER.txt").write_text(README)
        (base/"generate.sh").write_text(SCRIPT)
        (base/"SOURCE-SHA256SUMS").write_text("".join(
            hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.relative_to(src).as_posix()+"\n"
            for p in sorted(src.rglob("*")) if p.is_file()))
        with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
            for p in sorted(base.rglob("*")):
                if p.is_file():
                    rel=base.name+"/"+p.relative_to(base).as_posix()
                    info=zipfile.ZipInfo(rel,(2026,12,31,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
                    info.external_attr=(0o100755 if p.name=="generate.sh" else 0o100644)<<16
                    z.writestr(info,p.read_bytes())
        print("PASS source-only archive",output.name)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("zip",type=Path);a=p.parse_args();package(a.zip)
