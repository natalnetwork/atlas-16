#!/usr/bin/env python3
"""Private fitted-project handoff inventory kit, read-only on the selected project."""
import argparse,hashlib,json,tempfile,zipfile
from pathlib import Path
from atlas_document_v4_handoff_preflight import PIN_NAMES,REV,check_gate
from package_atlas_document_v4_map import NAME_R2
from package_atlas_document_v4_rebuild_fit import NAME as BUILD
from package_atlas_document_v4_timing import NAME as TIMING,package as timing_package
NAME='Atlas16-Document-v4-Handoff-Preflight-R2';RESULT='Atlas16-Document-v4-Handoff-Preflight-R2-Evidence.zip'
SCRIPT='''#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
here="$(cd "$(dirname "$0")" && pwd)"
project="${1:-$HOME/Downloads/@BUILD@/@MAP@}"
project="$(cd "$project" && pwd)"
python3 "$here/verify_local.py" "$project"
python3 "$here/preflight.py" "$here/preflight-gate.json" "$project" "$here/@RESULT@"
python3 "$here/verify_local.py" "$project"
printf '\\nErgebnis: %s/@RESULT@\\nKeine BSP-Erzeugung, kein FPGA-Programmer.\\n' "$here"
'''.replace('@BUILD@',BUILD).replace('@MAP@',NAME_R2).replace('@RESULT@',RESULT)
def package(combined,rebuild,mapkit,out):
 if out.exists() or out.is_symlink():raise ValueError('refusing overwrite')
 with tempfile.TemporaryDirectory() as td:
  t=Path(td)/'timing.zip';timing_package(combined,rebuild,t)
  with zipfile.ZipFile(t) as z:gate_raw=z.read(TIMING+'/map-gate.json');verify=z.read(TIMING+'/verify_local.py')
 gate=json.loads(gate_raw)
 with zipfile.ZipFile(mapkit) as z:
  source=z.read(NAME_R2+'/SOURCE-SHA256SUMS');qsys=z.read(NAME_R2+'/QSYS-SHA256SUMS')
 if hashlib.sha256(source).hexdigest()!=gate['source_manifest_sha256'] or hashlib.sha256(qsys).hexdigest()!=gate['qsys_manifest_sha256']:raise ValueError('map kit manifest differs from actual fit')
 source_pins={n:h for h,n in (ln.split('  ',1) for ln in source.decode().splitlines())}
 qsys_pins={'qsys/'+n:h for h,n in (ln.split('  ',1) for ln in qsys.decode().splitlines())}
 pins={n:(source_pins|qsys_pins)[n] for n in PIN_NAMES}
 p={'revision':REV,'physical_access_allowed':False,'fit_success':True,'pins':pins,'fit_gate_sha256':hashlib.sha256(gate_raw).hexdigest()};check_gate(p)
 files={'map-gate.json':gate_raw,'verify_local.py':verify,'preflight-gate.json':json.dumps(p,sort_keys=True,indent=2).encode()+b'\n','preflight.py':Path(__file__).with_name('atlas_document_v4_handoff_preflight.py').read_bytes(),'preflight.sh':SCRIPT.encode(),'START-HIER.txt':f'''ATLAS16 – HPS HANDOFF NUR INVENTAR, KEINE GENERIERUNG\n\nAus diesem Ordner:\n  bash preflight.sh ~/Downloads/{BUILD}/{NAME_R2}\n\nKeine Kompilierung, keine FPGA-Verbindung; Ergebnis in diesem Ordner: {RESULT}\n'''.encode()}
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for n,b in files.items():z.writestr(NAME+'/'+n,b)
 with zipfile.ZipFile(out) as z:
  if z.testzip() is not None:raise ValueError('archive readback failed')
 print(out.name,out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('combined',type=Path);p.add_argument('rebuild',type=Path);p.add_argument('mapkit',type=Path);p.add_argument('output',type=Path);a=p.parse_args();package(a.combined,a.rebuild,a.mapkit,a.output)
