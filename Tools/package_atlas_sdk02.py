#!/usr/bin/env python3
"""Deterministic offline SDK 0.2 package; exact native ATX2 demo image."""
import argparse,base64,hashlib,re,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
sys.path.insert(0,str(ROOT/"Software/sdk"))
from atlasfs import build_image,parse_image
from atlas_basic import compile_source as basic
from atlas_python import compile_source as python
from atlas_c import compile_source as c
from atlas_jack import compile_source as jack
from atlas_program import run
def package(output):
    sdk=ROOT/"Software/sdk";tools=ROOT/"Software/tools"
    data={"sdk/"+p.name:p.read_bytes() for p in sdk.iterdir() if p.is_file()}
    for n in ("atlasfs.py","atlas_exchange.py"):data["sdk/"+n]=(tools/n).read_bytes()
    for n in ("atlas_program_v1.md","atlas_os_api_v1.md","atlas_languages_02.md","atlas_basic_01.md","atlas_c_01.md","atlas_os_graphics_api_draft.md"):
        data["spec/"+n]=(ROOT/"Spec"/n).read_bytes()
    data["sdk/README.md"]=data["sdk/README.md"].replace(b"../../Spec/",b"../spec/")
    html="Atlas-16-OS-Runtime-0.8-Exchange.html"
    files={}
    for stem,output_bytes in (("HELLO",b"HELLO ATLAS16\n"),("LOOPDEMO",b"12345\n"),("NUMDEMO",b"-32768\n32768\n")):
        variants=[f((sdk/(stem+ext)).read_text()) for f,ext in [(basic,".BAS"),(python,".py"),(c,".c")]]
        if stem!="HELLO":assert variants[0]==variants[1]==variants[2]
        jraw=jack((sdk/(stem+".jack")).read_text())
        for raw in variants+[jraw]:
            r=run(raw,api=True);assert (r.value,r.output)==(42,output_bytes)
        if stem=="HELLO":assert jraw==variants[0]
        if stem=="LOOPDEMO":
            files["JACK.ATX"]=jraw;data["programs/JACK.ATX"]=jraw
        files[stem+".ATX"]=variants[0];data["programs/"+stem+".ATX"]=variants[0]
    gfx=[f((sdk/("BARDEMO"+ext)).read_text(),graphics=True) for f,ext in [(basic,".BAS"),(python,".py"),(c,".c")]]
    assert gfx[0]==gfx[1]==gfx[2]==jack((sdk/"BARDEMO.jack").read_text(),graphics=True)
    r=run(gfx[0],api=True,graphics=True)
    assert (r.value,r.graphics)==(42,((0,0,854,480,3),)+tuple((x,20,7,4,224) for x in (10,20,30,40)))
    data["graphics/BARDEMO.ATX"]=gfx[0]
    data["SDK02.IMG"]=build_image(files)
    assert {e.name:e.data for e in parse_image(data["SDK02.IMG"]).entries}==files
    # Specialize only the packaged runtime's initial image, not its
    # CPU model/ROM or the general-purpose Exchange runtime in the repo.
    runtime=(ROOT/"Software/simulator"/html).read_text()
    embedded=base64.b64encode(data["SDK02.IMG"]).decode("ascii")
    runtime,count=re.subn(r'(const DEMO=Uint8Array.from\(atob\(")[A-Za-z0-9+/=]+(")',lambda m:m.group(1)+embedded+m.group(2),runtime)
    assert count==1,"expected single default image"
    assert runtime.count("Demo-Abbild (nur lesen)")==2
    runtime=runtime.replace("Demo-Abbild (nur lesen)","SDK02.IMG (eingebaut, nur lesen)")
    for old,new in [
        ('<button id="demo">Demo laden</button>','<button id="demo">SDK02 laden</button>'),
        ('MOUNT\nDIR\nMORE\nTYPE A.TXT\nRUN HELLO.ATX\nRUN COUNT.ATX\nRUN API.ATX',
         'MOUNT\nDIR\nRUN LOOPDEMO.ATX\nRUN NUMDEMO.ATX\nRUN JACK.ATX\nRUN HELLO.ATX'),
        ('placeholder="Monitor: PUTHEX 002A"','placeholder="MOUNT / RUN LOOPDEMO.ATX"'),
    ]:
        assert runtime.count(old)==1,old
        runtime=runtime.replace(old,new)
    data[html]=runtime.encode("utf-8")
    data["START-HIER.txt"]=(
        "ATLAS16 — SDK 0.2: BASIC, Python, C und erster Jack-Client\n\n"
        "1. ZIP entpacken, Atlas-16-OS-Runtime-0.8-Exchange.html im Browser öffnen.\n"
        "2. SDK02.IMG ist bereits im Browser eingebaut. Kein manuelles Einlegen nötig.\n"
        "3. Start → MOUNT → DIR → RUN LOOPDEMO.ATX. Erwartet: 12345 und RUN OK 0x002A.\n"
        "4. RUN NUMDEMO.ATX zeigt -32768 und 32768. RUN JACK.ATX zeigt die gleiche Schleife. RUN HELLO.ATX ist der Basistest.\n\n"
        "SDK02.IMG enthält ATX2-Gastprogramme. Mit SDK02 laden jederzeit wiederherstellen. Der .hack-Monitor-Import ist separat.\nDer Browser ist nur ein funktionales\n"
        "CPU-Modell. Keine physische Hardwarefreigabe, kein FPGA-Timing, keine SD-Schreibzugriffe.\n\n"
        "Eigenes Programm auf dem PC übersetzen (im Verzeichnis sdk):\n"
        "  python3 atlas_basic.py LOOPDEMO.BAS MYPROG.ATX\n"
        "  python3 atlas_python.py LOOPDEMO.py MYPROG2.ATX\n"
        "  python3 -m pip install -r requirements-c.txt\n"
        "  python3 atlas_c.py LOOPDEMO.c MYPROG3.ATX\n"
        "  python3 atlas_jack.py LOOPDEMO.jack JACKNEW.ATX\n"
        "Windows: py -3 statt python3. BASIC, Python und C erzeugen für das Schleifenbeispiel dieselben Bytes; Jack dasselbe Ergebnis.\n"
        "  python3 atlasfs.py pack MYDISK.IMG MYPROG.ATX=MYPROG.ATX\n"
        "Dann MYDISK.IMG laden, Start, MOUNT, RUN MYPROG.ATX. Neue Dateien werden nicht überschrieben.\n\n"
        "BARDEMO: Vier Rechtecke mit einer Schleife. graphics/BARDEMO.ATX benötigt\n"
        "das opt-in native Grafikprofil, nicht die mitgelieferte Text-Runtime.\n"
        "Noch keine vollständigen C/Python/GFA-BASIC/Jack-Implementierungen oder On-Machine-Compiler.\n"
    ).encode("utf-8")
    data["SHA256SUMS.txt"]="".join(f"{hashlib.sha256(b).hexdigest()}  {n}\n" for n,b in sorted(data.items())).encode()
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,"x",zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(data.items()):
            zi=zipfile.ZipInfo("Atlas-SDK-0.2/"+n,date_time=(1980,1,1,0,0,0))
            zi.compress_type=zipfile.ZIP_DEFLATED;zi.external_attr=0o100644<<16
            z.writestr(zi,b)
    with zipfile.ZipFile(output) as z:
        assert z.testzip() is None and len(z.namelist())==len(data)
        for n,b in data.items():assert z.read("Atlas-SDK-0.2/"+n)==b
    return hashlib.sha256(output.read_bytes()).hexdigest(),len(data)
if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument("output",type=Path);args=cli.parse_args()
    sha,count=package(args.output);print(f"PASS SDK 0.2 ZIP {count} entries SHA256 {sha}")
