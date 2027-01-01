#!/usr/bin/env python3
"""Private source-only 45 MHz Qsys generation bundle, no board programming.
Includes exact reviewed previous pixel PLL files, not a fake 45 MHz PLL.
"""
import argparse,hashlib,tarfile,tempfile,zipfile,subprocess,re
from pathlib import Path
from prepare_atlas_document_clock45 import generate,sha,need
from package_atlas_rom720_cold_r2 import PLL_PINS,EVIDENCE_PIN
from package_atlas_file_document_qsys import SCRIPT as QSYS_SCRIPT
NAME='Atlas16-Document45-Qsys'
README='''ATLAS16 — Vollständiger Document/HPS-Quellentwurf mit 45 MHz
================================================================
ROM, Timer, UART/MIDI, RTC, Qsys-Metadaten und System-Pixeltakt sind
getrennt angepasst. Dieser Stand ist noch keine vollständige FPGA-Freigabe.

1. ZIP in neuen Ordner entpacken; der FPGA muss nicht verbunden sein.
2. Terminal in diesem Ordner: bash run.sh
3. Dateien Atlas16-Document45-Qsys-Evidence.tar.gz und
   Atlas16-Document45-SystemPLL-Evidence.tar.gz aus demselben Ordner
   zurückschicken (auch bei Fehlern). Kein Assembler oder Programmer.

Der bereits verifizierte echte 74,242424-MHz-Pixel-PLL liegt unter pll/.
Der zweite Schritt versucht mittels Quartus ip-generate den zusätzlichen
echten System-PLL zu generieren. Falls die CLI ihn nicht erzeugt, in
Quartus IP Catalog den atlas_system_pll generieren: Cyclone V Integer-N, Referenz
50 MHz, Ausgang exakt 45 MHz, direct, Phase 0 ps, Duty 50%, rst und locked.
Nicht den vorhanden Pixeltakt-PLL umkonfigurieren. Erst nach geprüfter
Qsys-Generierung/Clock-/Reset-Verdrahtung folgen Map/Fit/TimeQuest und
neuer HPS-Boot-/Treiberabgleich. Keinesfalls diese ROM-Datei eigenständig
auf einen alten 50-MHz-Build laden.

Das Paket enthält absichtlich keine QSF, .sof, .rbf oder generierten
HPS-Netzlisten. Qsys ist source-only; die vorherige 50-MHz-Generierung
wird nicht als 45-MHz-Nachweis wiederverwendet.
'''
# Official Altera PLL ip-generate example and parameter names from the exact
# actual 25.1 vendor QIP. CLI availability/output are verified on the user's
# installed tool, not assumed; failure evidence is always retained.
PLL_SCRIPT=r'''#!/usr/bin/env bash
set -u -o pipefail
export LC_ALL=C
cd "$(dirname -- "$0")" || exit 1
out="$PWD/generated-system-pll"
archive="$PWD/Atlas16-Document45-SystemPLL-Evidence.tar.gz"
[[ ! -e "$out" && ! -e "$archive" ]] || { echo "Frischen Projektordner verwenden"; exit 2; }
mkdir "$out" || exit 2
ip="${IP_GENERATE:-$HOME/altera_lite/25.1std/quartus/sopc_builder/bin/ip-generate}"
if [[ ! -x "$ip" ]]; then echo "ip-generate nicht gefunden: $ip" | tee "$out/ip-generate.log"; result=127
else
 "$ip" --output-directory="$out" --file-set=QUARTUS_SYNTH --component-name=altera_pll --output-name=atlas_system_pll --system-info=DEVICE_FAMILY="Cyclone V" --component-param=gui_pll_mode="Integer-N PLL" --component-param=gui_reference_clock_frequency=50.0 --component-param=gui_output_clock_frequency0=45.0 --component-param=gui_phase_shift0=0 --component-param=gui_duty_cycle0=50 --component-param=gui_operation_mode=direct --component-param=gui_use_locked=true --component-param=gui_number_of_clocks=1 2>&1 | tee "$out/ip-generate.log"
 result=${PIPESTATUS[0]}
fi
printf '%s\n' "$result" > "$out/ip-generate.exit-code"
if find "$out" -type l -print -quit | grep -q .; then echo "Unerwarteter Symlink";exit 3;fi
tar -czf "$archive" -C "$out" . || exit 3
echo "System-PLL Evidence: $archive (Exit $result)"
exit "$result"
'''
RUN_SCRIPT=r'''#!/usr/bin/env bash
set -u
cd "$(dirname -- "$0")" || exit 1
bash generate.sh
q=$?
bash generate_system_pll.sh
p=$?
printf 'Qsys Exit %s, System-PLL Exit %s\n' "$q" "$p"
[[ "$q" == 0 && "$p" == 0 ]]
'''
def package(r8,pixel_evidence,out):
 need(not out.exists() and not out.is_symlink(),'refuse overwrite');need(sha(pixel_evidence.read_bytes())==EVIDENCE_PIN,'not exact verified pixel PLL evidence')
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)/'source-profile';generate(r8,d);rows={}
  # User's Qsys generate workflow stays standalone; board sources are explicitly non-buildable until Qsys review.
  for f in sorted(d.rglob('*')):
   if f.is_file():
    n=str(f.relative_to(d));n='source/'+n[len('qsys_source/'):] if n.startswith('qsys_source/') else 'candidate/'+n;rows[n]=f.read_bytes()
  with tarfile.open(pixel_evidence,'r:gz') as t:
   for n,h in PLL_PINS.items():
    m=t.getmember(n);need(m.isfile() and m.size<100000,'invalid PLL member');b=t.extractfile(m).read();need(sha(b)==h,'PLL hash');rows[n]=b
  rows['generate.sh']=QSYS_SCRIPT.replace('Atlas16-Document-Qsys-Evidence.tar.gz','Atlas16-Document45-Qsys-Evidence.tar.gz').encode()
  rows['START-HIER.txt']=README.encode();rows['generate_system_pll.sh']=PLL_SCRIPT.encode();rows['run.sh']=RUN_SCRIPT.encode()
  # Script checks exactly files under source prior to vendor generation.
  rows['SOURCE-SHA256SUMS']=''.join(f'{sha(b)}  {n[len("source/"):]}\n' for n,b in sorted(rows.items()) if n.startswith('source/')).encode()
  rows['CANDIDATE-SHA256SUMS']=''.join(f'{sha(b)}  {n}\n' for n,b in sorted(rows.items()) if n.startswith(('candidate/','pll/'))).encode()
  need(not any(n.endswith(('.sof','.rbf','.jic','.pof','.qsf')) for n in rows),'unexpected physical project or image')
  with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
   for n,b in sorted(rows.items()):i=zipfile.ZipInfo(NAME+'/'+n,(2027,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
  with zipfile.ZipFile(out) as z:
   need(z.testzip() is None and len(z.namelist())==len(rows) and all(z.read(NAME+'/'+n)==b for n,b in rows.items()),'archive mismatch');z.extractall(td)
  extracted=Path(td)/NAME
  subprocess.run(['bash','-n','generate.sh','generate_system_pll.sh','run.sh'],cwd=extracted,check=True)
  subprocess.run(['sha256sum','-c','../SOURCE-SHA256SUMS'],cwd=extracted/'source',check=True,stdout=subprocess.DEVNULL)
  subprocess.run(['sha256sum','-c','CANDIDATE-SHA256SUMS'],cwd=extracted,check=True,stdout=subprocess.DEVNULL)
  print('PASS',len(rows),'source-only kit files, generated PLL still required',sha(out.read_bytes()))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('r8',type=Path);p.add_argument('pixel_evidence',type=Path);p.add_argument('out',type=Path);a=p.parse_args();package(a.r8,a.pixel_evidence,a.out)
