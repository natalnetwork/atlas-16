"""Package the independently verified API runtime and first Python dialect."""
import argparse,hashlib,zipfile,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Software/sdk'))
from atlas_python import compile_source

def package(output):
    sdk=ROOT/'Software/sdk';data={n:(sdk/n).read_bytes() for n in ('atlas_os_api.py','atlas_python.py','HELLO.py','atlasos.h','README.md')}
    data['Atlas-16-OS-Runtime-0.4.html']=(ROOT/'Software/simulator/Atlas-16-OS-Runtime-0.4.html').read_bytes()
    data['API.ATX']=compile_source(data['HELLO.py'].decode('utf-8'))
    data['START-HIER.txt']=('ATLAS16 — erste AtlasOS-API und AtlasPython 0.1\n\n'
       '1. ZIP entpacken und Atlas-16-OS-Runtime-0.4.html im Browser öffnen.\n'
       '2. Hack+ auswählen, Start drücken. MOUNT, dann RUN API.ATX eingeben.\n'
       '3. Erwartet: HELLO ATLAS16, RUN OK 0x002A. Das ist der echte Gast-ROM-Code\n'
       '   im funktionalen Simulator, keine physische FPGA-Freigabe.\n\n'
       'Eigenes Programm: HELLO.py ändern und als neue Datei kompilieren:\n'
       '   python3 atlas_python.py HELLO.py MYPROG.ATX\n'
       'Unter Windows: py -3 atlas_python.py HELLO.py MYPROG.ATX\n'
       'MYPROG.ATX in ein normales AtlasFS-Abbild packen (separates Austauschwerkzeug),\n'
       'Abbild im Browser laden, MOUNT und RUN MYPROG.ATX. Alte ROMs verstehen ATX2\n'
       'noch nicht; sie werden ausdrücklich nicht überschrieben. C/BASIC/Jack-Bindings\n'
       'sind geplant, AtlasPython ist der erste getestete Sprach-Client.\n').encode()
    output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,'x',zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(data.items()):z.writestr('AtlasPython-0.1/'+n,b)
    with zipfile.ZipFile(output) as z:
        assert len(z.namelist())==len(data) and z.testzip() is None
        for n,b in data.items():assert z.read('AtlasPython-0.1/'+n)==b
    return hashlib.sha256(output.read_bytes()).hexdigest(),len(data)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);a=p.parse_args()
    digest,n=package(a.output);print(f'PASS {n} entries SHA256 {digest}')
