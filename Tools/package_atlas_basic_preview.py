"""Deterministic Atlas BASIC 0.1 demo package; existing runtime stays unchanged."""
import argparse
import hashlib
from pathlib import Path
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'Software/sdk'),str(ROOT/'Software/tools')]
from atlas_basic import compile_source
from atlasfs import build_image, parse_image
from atlas_program import run

def package(output):
    sdk=ROOT/'Software/sdk';tool=ROOT/'Software/tools'
    files={name:(sdk/name).read_bytes() for name in ('atlas_basic.py','atlas_os_api.py','HELLO.BAS','README.md')}
    files['atlasfs.py']=(tool/'atlasfs.py').read_bytes()
    files['Atlas-16-OS-Runtime-0.5.1.html']=(ROOT/'Software/simulator/Atlas-16-OS-Runtime-0.5.1.html').read_bytes()
    raw=compile_source(files['HELLO.BAS'].decode('ascii'))
    r=run(raw,api=True);assert (r.output,r.value)==(b'HELLO ATLAS16\n',42)
    files['DEMO.ATLASFS']=build_image({'HELLO.BAS':files['HELLO.BAS'],'HELLO.ATX':raw})
    assert {e.name:e.data for e in parse_image(files['DEMO.ATLASFS']).entries}=={'HELLO.BAS':files['HELLO.BAS'],'HELLO.ATX':raw}
    files['START-HIER.txt']=('ATLAS BASIC 0.1 — erster nativer AtlasOS Sprach-Client\n\n'
      '1. ZIP entpacken; Atlas-16-OS-Runtime-0.5.1.html im Browser öffnen.\n'
      '2. Über AtlasFS-Abbild DEMO.ATLASFS auswählen, dann Start.\n'
      '3. MOUNT, DIR, TYPE HELLO.BAS und RUN HELLO.ATX eingeben.\n'
      '   Erwartet: HELLO ATLAS16 und RUN OK 0x002A. Vollbild möglich.\n'
      '   Das ist nativ interpretierter ATX2-Code im funktionalen Simulator,\n'
      '   keine FPGA-/Board-Freigabe.\n\n'
      'Eigenes Programm: HELLO.BAS kopieren und bearbeiten. Python 3.10+\n'
      'auf PC unter Linux/Windows verwenden (Windows: py -3):\n'
      '   python3 atlas_basic.py HELLO.BAS HELLO.ATX\n'
      '   python3 atlasfs.py pack MYDISK.ATLASFS HELLO.ATX=HELLO.ATX HELLO.BAS=HELLO.BAS\n'
      'Neues Abbild im Browser wählen, Start, MOUNT und RUN HELLO.ATX.\n'
      'Keine Ausgabedatei wird überschrieben. Die Demo nutzt absichtlich\n'
      'noch keinen interaktiven BASIC-Editor oder Compiler auf der FPGA-CPU.\n'
    ).encode('utf-8')
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,'x') as z:
        for name,data in sorted(files.items()):
            info=zipfile.ZipInfo('Atlas-BASIC-0.1/'+name,(2026,12,28,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,data)
    with zipfile.ZipFile(output) as z:
        assert len(z.namelist())==len(files) and z.testzip() is None
        for name,data in files.items():assert z.read('Atlas-BASIC-0.1/'+name)==data
    return hashlib.sha256(output.read_bytes()).hexdigest(),len(files)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);a=p.parse_args()
    digest,n=package(a.output);print(f'PASS {n} entries SHA256 {digest}')
