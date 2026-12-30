"""Produce a compact standalone C compiler kit using the unmodified SDK32 runtime."""
import argparse,base64,hashlib,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'Software/sdk'),str(ROOT/'Software/tools'),str(ROOT/'Tools')]
from atlas_c import compile_source
from atlasfs import parse_image,update_copy
from atlas_program import run
SDK_SHA="49e9c195fd22e5977923624c9ddb3a8ae27a82dd79dca52c15b3fb32af53d69a"
DISK_SHA="3310e5f00160be81514cc9757e129400f7b84ba7c2c63678e94fcde9a41f4f51"
RUNTIME_NAME="Atlas16-Desktop-Runtime-0.38.html"
DEFAULT_RUNTIME_NAME="START-ATLAS-C.html"
PREFIX="Atlas-C-0.3/"
EXPECTED={"CHELLO":(0,b"Hello Atlas16!\n"),"CSUM":(42,b"Summe ohne 3:\n12\n"),
          "CBITS":(1,b"Bit 2 gesetzt, Bit 1 frei.\n1\n")}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def kit_profile(m11b=False,m11c=False,m11d=False,m11e=False,m11f=False,m11g=False,m11h=False):
    if m11h:
        return "Atlas-C-0.10/","C10.IMG",kit_profile(m11g=True)[2]|{"CFAST":(42,b"Direkte Rueckkehr: 42\n")}
    if m11g:
        return "Atlas-C-0.9/","C09.IMG",kit_profile(m11f=True)[2]|{"CSHARE":(42,b"Geteilte Funktion: 42\n")}
    if m11f:
        return "Atlas-C-0.8/","C08.IMG",kit_profile(m11e=True)[2]|{"CRETURN":(42,b"Fruehe Rueckgabe: 42\n")}
    if m11e:
        return "Atlas-C-0.7/","C07.IMG",kit_profile(m11d=True)[2]|{"CFUNC":(42,b"Funktion: 42\n")}
    if m11d:
        return "Atlas-C-0.6/","C06.IMG",kit_profile(m11c=True)[2]|{"CARRAY":(42,b"Summe: 42\n")}
    if m11c:
        return "Atlas-C-0.5/","C05.IMG",kit_profile(True)[2]|{"CDIV":(2,b"Gruppen: 14\nRest: 2\n")}
    if m11b:
        return "Atlas-C-0.4/","C04.IMG",EXPECTED|{"CMATH":(165,b"Offset: 165\nMaske: 128\nSigned: -2048\n")}
    return PREFIX,"C03.IMG",EXPECTED
def embed_runtime(original,prior,disk,disk_name):
    # Exact expected SDK32 payload; never recompile or modify guest ROM.
    old=base64.b64encode(prior);new=base64.b64encode(disk)
    anchor=b'const DEMO=Uint8Array.from(atob("'+old+b'"'
    if original.count(anchor)!=1 or original.count(b'APPS32.IMG')!=4:
        raise ValueError("unexpected SDK32 embedded-disk layout")
    patched=original.replace(anchor,b'const DEMO=Uint8Array.from(atob("'+new+b'"',1).replace(b'APPS32.IMG',disk_name.encode('ascii'))
    old_handler=b'$("demo").onclick=()=>{diskBytes=DEMO;'
    new_handler=b'$("demo").onclick=()=>{diskBytes=DEMO;atlasDiskName="'+disk_name.encode('ascii')+b'";atlasDiskExplicit=false;'
    if patched.count(old_handler)!=1:raise ValueError("unexpected SDK32 demo handler")
    return patched.replace(old_handler,new_handler,1)

def embed_c05_runtime(original,prior,disk):
    return embed_runtime(original,prior,disk,"C05.IMG")

def package(sdk,output,*,m11b=False,m11c=False,default_c05=False,m11d=False,m11e=False,m11f=False,m11g=False,m11h=False):
    if m11h:m11g=True
    if not m11g or default_c05:raise ValueError('Historical kits need their historical checkout; use --m11g or --m11h for the current compiler')
    m11f=True
    m11e=True
    m11c=m11d=True
    package_prefix,disk_name,expected=kit_profile(m11b,m11c,m11d,m11e,m11f,m11g,m11h)
    assert sha(sdk.read_bytes())==SDK_SHA
    with zipfile.ZipFile(sdk) as z:
        prefix="Atlas-Native-App-SDK-0.32/"
        members={i.filename[len(prefix):]:z.read(i) for i in z.infolist()}
        assert all(i.filename.startswith(prefix) for i in z.infolist())
        assert len(members)==len(z.infolist()) and z.testzip() is None
        for line in members["SHA256SUMS.txt"].decode().splitlines():
            digest,name=line.split("  ",1);assert sha(members[name])==digest
    prior=members["APPS32.IMG"];assert sha(prior)==DISK_SHA
    old={e.name:e.data for e in parse_image(prior).entries}
    updates={}
    for name,(value,out) in expected.items():
        source=(ROOT/'Software/sdk'/(name+".c")).read_bytes()
        raw=compile_source(source.decode(),shared_calls=m11g and name=="CSHARE",fast_shared_calls=m11h and name=="CFAST");r=run(raw,api=True)
        assert (r.value,r.output)==(value,out)
        updates[name+".C"]=source;updates[name+".ATX"]=raw
    disk=update_copy(prior,updates)
    assert {e.name:e.data for e in parse_image(disk).entries}==old|updates
    if m11d:
        files={DEFAULT_RUNTIME_NAME:embed_runtime(members[RUNTIME_NAME],prior,disk,disk_name),disk_name:disk}
    elif default_c05:
        package_prefix="Atlas-C-0.5-R2/"
        files={DEFAULT_RUNTIME_NAME:embed_c05_runtime(members[RUNTIME_NAME],prior,disk),disk_name:disk}
    else:
        files={RUNTIME_NAME:members[RUNTIME_NAME],disk_name:disk}
    for name in expected:
        files["examples/"+name+".c"]=updates[name+".C"]
        files["examples/"+name+".ATX"]=updates[name+".ATX"]
    for name in ("atlas_c.py","atlas_os_api.py","atlasos.h","atlasos_graphics_draft.h","requirements-c.txt"):
        files["sdk/"+name]=(ROOT/"Software/sdk"/name).read_bytes()
    files["sdk/atlasfs.py"]=(ROOT/"Software/tools/atlasfs.py").read_bytes()
    files["Handbuch/AtlasC-Handbuch.pdf"]=(ROOT/"Doc/AtlasC-Handbuch.pdf").read_bytes()
    files["Handbuch/atlas_c_03.md"]=(ROOT/"Spec/atlas_c_03.md").read_bytes()
    files["START-HIER.txt"]="""ATLAS C 0.3 — M11a / Offline-Emulator
Unveränderte Runtime 0.38 des SDK 0.32. Kein neuer ROM-Build,
keine FPGA-Programmierung, kein nativer Compiler.

1. ZIP vollständig entpacken.
2. Atlas16-Desktop-Runtime-0.38.html im Browser öffnen.
3. AtlasFS-Abbild auswählen: C03.IMG (nicht Demo laden).
4. Start drücken, automatische Einbindung abwarten.
5. RUN CHELLO.ATX -> Hello Atlas16!, Ergebnis 0.
   RUN CSUM.ATX   -> Summe ohne 3: / 12, Ergebnis 42.
   RUN CBITS.ATX  -> Bit 2 gesetzt, Bit 1 frei. / 1, Ergebnis 1.
   Alle Quelldateien stehen auch im Ordner examples.

Eigene Programme: PC-Zeilen in Terminal im entpackten Ordner:
  python3 -m venv .venv
  . .venv/bin/activate
  python -m pip install -r sdk/requirements-c.txt
  python sdk/atlas_c.py examples/CHELLO.c OWN.ATX
  python sdk/atlasfs.py copy C03.IMG OWN.IMG OWN.ATX=OWN.ATX
Windows CMD: py -3 -m venv .venv, dann .venv\\Scripts\\activate
und dieselben python-Zeilen. Compiler/Image-Werkzeug erzeugen
nur neue Dateien, niemals Original oder physische Datenträger
überschreiben. Im Emulator OWN.IMG auswählen, Start, RUN OWN.ATX.

Handbuch/AtlasC-Handbuch.pdf: sechs Einstiegslektionen ohne
Vorwissen. atlas_c_03.md: implementierter Sprachumfang.
Noch keine vollständige ANSI-C-Implementierung, keine GUI-Apps,
kein direkter Hardwarezugriff. Atlas BASIC und Systembuch separat.
""".encode()
    if m11b or m11c:
        files["Handbuch/atlas_c_04.md"]=(ROOT/"Spec/atlas_c_04.md").read_bytes()
        files["START-HIER.txt"]=files["START-HIER.txt"].decode().replace("ATLAS C 0.3 — M11a","ATLAS C 0.4 — M11b").replace("C03.IMG","C04.IMG").replace("   Alle Quelldateien","   RUN CMATH.ATX  -> Offset: 165 / Maske: 128 / Signed: -2048. Ergebnis 165.\n   Alle Quelldateien").replace("atlas_c_03.md: implementierter Sprachumfang.","atlas_c_03.md und atlas_c_04.md: implementierter Sprachumfang.").encode()
    if m11c:
        files["Handbuch/atlas_c_05.md"]=(ROOT/"Spec/atlas_c_05.md").read_bytes()
        files["START-HIER.txt"]=files["START-HIER.txt"].decode().replace("ATLAS C 0.4 — M11b","ATLAS C 0.5 — M11c").replace("C04.IMG","C05.IMG").replace("   Alle Quelldateien","   RUN CDIV.ATX   -> Gruppen: 14 / Rest: 2. Ergebnis 2.\n   Alle Quelldateien").replace("atlas_c_03.md und atlas_c_04.md","atlas_c_03.md, atlas_c_04.md und atlas_c_05.md").encode()
    if default_c05:
        files["START-HIER.txt"]=files["START-HIER.txt"].decode().replace("ATLAS C 0.5 — M11c","ATLAS C 0.5 — R2").replace("Unveränderte Runtime 0.38 des SDK 0.32.","Runtime 0.38 mit eingebautem C05.IMG statt APPS32.IMG.").replace("Atlas16-Desktop-Runtime-0.38.html im Browser öffnen.","START-ATLAS-C.html im Browser öffnen.").replace("AtlasFS-Abbild auswählen: C05.IMG (nicht Demo laden).","C05.IMG ist bereits eingebaut. Keine zusätzliche Auswahl nötig.").encode()
    if m11d:
        files["Handbuch/atlas_c_06.md"]=(ROOT/"Spec/atlas_c_06.md").read_bytes()
        files["START-HIER.txt"]=files["START-HIER.txt"].decode().replace("ATLAS C 0.5 — M11c","ATLAS C 0.6 — M11d").replace("Unveränderte Runtime 0.38 des SDK 0.32.","Runtime 0.38 mit eingebautem C06.IMG statt APPS32.IMG.").replace("Atlas16-Desktop-Runtime-0.38.html im Browser öffnen.","START-ATLAS-C.html im Browser öffnen.").replace("AtlasFS-Abbild auswählen: C05.IMG (nicht Demo laden).","C06.IMG ist bereits eingebaut. Keine zusätzliche Auswahl nötig.").replace("C05.IMG","C06.IMG").replace("   Alle Quelldateien","   RUN CARRAY.ATX -> Summe: 42. Ergebnis 42.\n   OPEN CARRAY.C  -> unveränderter C-Quelltext im AtlasEdit.\n   Alle Quelldateien").replace("atlas_c_05.md","atlas_c_05.md und atlas_c_06.md").replace("sechs Einstiegslektionen","sieben Einstiegslektionen").encode()
    if m11e:
        files["Handbuch/atlas_c_07.md"]=(ROOT/"Spec/atlas_c_07.md").read_bytes()
        files["START-HIER.txt"]=files["START-HIER.txt"].decode().replace("ATLAS C 0.6 — M11d","ATLAS C 0.7 — M11e").replace("C06.IMG","C07.IMG").replace("   Alle Quelldateien","   RUN CFUNC.ATX  -> Funktion: 42. Ergebnis 42.\n   OPEN CFUNC.C   -> vollständiger C-Quelltext in AtlasEdit.\n   Alle Quelldateien").replace("atlas_c_06.md","atlas_c_06.md und atlas_c_07.md").replace("sieben Einstiegslektionen","acht Einstiegslektionen").encode()
    if m11f:
        files["Handbuch/atlas_c_08.md"]=(ROOT/"Spec/atlas_c_08.md").read_bytes()
        files["START-HIER.txt"]=files["START-HIER.txt"].decode().replace("ATLAS C 0.7 — M11e","ATLAS C 0.8 — M11f").replace("C07.IMG","C08.IMG").replace("   Alle Quelldateien","   RUN CRETURN.ATX -> Fruehe Rueckgabe: 42. Ergebnis 42.\n   OPEN CRETURN.C  -> vollständiger C-Quelltext in AtlasEdit.\n   Alle Quelldateien").replace("atlas_c_07.md","atlas_c_07.md und atlas_c_08.md").replace("acht Einstiegslektionen","neun Einstiegslektionen").encode()
    if m11g:
        files["Handbuch/atlas_c_09.md"]=(ROOT/"Spec/atlas_c_09.md").read_bytes()
        files["START-HIER.txt"]=files["START-HIER.txt"].decode().replace("ATLAS C 0.8 — M11f","ATLAS C 0.9 — M11g").replace("C08.IMG","C09.IMG").replace("   Alle Quelldateien","   RUN CSHARE.ATX  -> Geteilte Funktion: 42. Ergebnis 42.\n   OPEN CSHARE.C   -> Quelltext in AtlasEdit.\n   Alle Quelldateien").replace("atlas_c_08.md","atlas_c_08.md und atlas_c_09.md").replace("neun Einstiegslektionen","zehn Einstiegslektionen").replace("Windows CMD:","Optional: python sdk/atlas_c.py examples/CSHARE.c SHARED.ATX --shared-calls\nDer Standard bleibt das schnellere Inline-Verfahren. Geteilte Funktionen sparen Platz,\nkosten aber zusätzliche Takte. Das Beispiel CSHARE braucht die Option.\nWindows CMD:").encode()
    if m11h:
        files["Handbuch/atlas_c_010.md"]=(ROOT/"Spec/atlas_c_010.md").read_bytes()
        files["START-HIER.txt"]=files["START-HIER.txt"].decode().replace("ATLAS C 0.9 — M11g","ATLAS C 0.10 — M11h").replace("C09.IMG","C10.IMG").replace("   Alle Quelldateien","   RUN CFAST.ATX   -> Direkte Rueckkehr: 42. Ergebnis 42.\n   OPEN CFAST.C    -> Quelltext in AtlasEdit.\n   Alle Quelldateien").replace("atlas_c_09.md","atlas_c_09.md und atlas_c_010.md").replace("zehn Einstiegslektionen","elf Einstiegslektionen").replace("Windows CMD:","Neu: python sdk/atlas_c.py examples/CFAST.c FAST.ATX --fast-shared-calls\nDer neue direkte Verteiler spart Takte gegenueber --shared-calls; Inline bleibt Standard.\nWindows CMD:").encode()
    files["SHA256SUMS.txt"]="".join(f"{sha(v)}  {k}\n" for k,v in sorted(files.items())).encode()
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,val in sorted(files.items()):
            info=zipfile.ZipInfo(package_prefix+name);info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,val)
    with zipfile.ZipFile(output) as z:
        assert not z.testzip()
        assert all(z.read(package_prefix+n)==b for n,b in files.items())
    print("PASS C10 kit" if m11h else "PASS C09 kit" if m11g else "PASS C08 kit" if m11f else "PASS C07 kit" if m11e else "PASS C06 kit" if m11d else "PASS C05 kit" if m11c else "PASS C04 kit" if m11b else "PASS C03 kit",len(files),"members; C10 default image only changed;" if m11h else "members; C09 default image only changed;" if m11g else "members; C08 default image only changed;" if m11f else "members; C07 default image only changed;" if m11e else "members; C06 default image only changed;" if m11d else "members; C05 default image only changed;" if default_c05 else "members; original SDK32 runtime byte-identical;",len(old),"original disk entries byte-identical,",len(updates),"C entries added; SHA256",sha(output.read_bytes()))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("sdk",type=Path);p.add_argument("output",type=Path);p.add_argument("--m11b",action="store_true");p.add_argument("--m11c",action="store_true");p.add_argument("--default-c05",action="store_true");p.add_argument("--m11d",action="store_true");p.add_argument("--m11e",action="store_true");p.add_argument("--m11f",action="store_true");p.add_argument("--m11g",action="store_true");p.add_argument("--m11h",action="store_true");a=p.parse_args();package(a.sdk,a.output,m11b=a.m11b,m11c=a.m11c,default_c05=a.default_c05,m11d=a.m11d,m11e=a.m11e,m11f=a.m11f,m11g=a.m11g,m11h=a.m11h)
