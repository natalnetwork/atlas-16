"""Build and self-test a compact, offline regular-image exchange demo."""
import argparse,hashlib,os,subprocess,sys,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
from atlasfs import build_image,parse_image
from atlas_fat32_exchange import Fat32Image
GUIDE="""ATLAS16 – FAT32-AUSTAUSCHTEST (PC / LINUX)
=======================================

Dies ist ein Referenztest mit zwei REGULÄREN DATEIEN:
FAT32.img ist ein echtes FAT32-Volume-Image (64 MiB).
ATLAS.img enthält ein natives AtlasFS-Image mit HELLO.BAS.

Kein FPGA, keine SD-Karte, kein USB-Stick nötig. Nicht auf ein
physisches Laufwerk schreiben oder ein echtes Gerät formatieren.
Das Python-Programm verändert keines der beiden Original-Images.
Es erzeugt ausschließlich neue Dateien in diesem Ordner.
Der Versuch unterstützt zunächst Dateien im Wurzelverzeichnis mit
kurzen DOS-Namen (8.3), maximal 4 MiB pro Datei. Lange Dateinamen,
Unterverzeichnisse und andere Profile werden ausdrücklich abgelehnt.

In einem Terminal im entpackten Ordner:

1. python3 atlas_fat32_exchange.py list FAT32.img

   Erwartet: PCTEXT.TXT

2. python3 atlas_fat32_exchange.py import FAT32.img ATLAS.img PCTEXT.TXT ATLAS-IMPORT.img
   python3 atlasfs.py inspect ATLAS-IMPORT.img

   Erwartet: HELLO.BAS und PCTEXT.TXT, im neuen AtlasFS-Image.

3. python3 atlas_fat32_exchange.py export ATLAS.img FAT32.img HELLO.BAS FAT32-EXPORT.img
   python3 atlas_fat32_exchange.py list FAT32-EXPORT.img

   Erwartet: HELLO.BAS und PCTEXT.TXT, im neuen FAT32-Image.

Optional, sofern mtools und dosfstools lokal vorhanden sind:
   mdir -i FAT32-EXPORT.img ::
   fsck.fat -n FAT32-EXPORT.img
   mcopy -i FAT32-EXPORT.img ::HELLO.BAS HELLO-PC.BAS

   Erwartet: HELLO-PC.BAS enthält PRINT "HELLO FROM ATLAS16"

Bei erneutem Test einen anderen neuen Ausgabenamen verwenden.
Eine existierende Datei wird niemals überschrieben.

Status: PC/Linux-Format- und Kopiertest. Die physische HPS-, FAT32-
Mount-, SD-/USB- und FPGA-Integration ist noch nicht freigegeben.
Eine Windows-Laufwerksprüfung wurde noch nicht durchgeführt.
"""
def run(*cmd,cwd=None):
    r=subprocess.run([str(x) for x in cmd],cwd=cwd,check=True,capture_output=True,text=True,timeout=60)
    return r.stdout
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--mtools",required=True,type=Path);p.add_argument("--dosfstools",required=True,type=Path);p.add_argument("--output",required=True,type=Path);a=p.parse_args()
    m=a.mtools.resolve();f=a.dosfstools.resolve()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);fat=d/"FAT32.img";atlas=d/"ATLAS.img"
        with fat.open("wb") as s:s.truncate(64*1024*1024)
        run(f/"mkfs.fat","--invariant","-F","32","-s","1","-f","2","-n","ATLASUSB",fat)
        pcf=d/"PCTEXT.TXT";pcf.write_bytes(b"Hello from the PC.\r\n");os.utime(pcf,(946684800,946684800))
        run(m/"mcopy","-m","-i",fat,pcf,"::PCTEXT.TXT");run(f/"fsck.fat","-n",fat)
        atlas.write_bytes(build_image({"HELLO.BAS":b'PRINT "HELLO FROM ATLAS16"\r\n'}))
        content={"START-HIER.txt":GUIDE.encode("utf-8"),"FAT32.img":fat.read_bytes(),"ATLAS.img":atlas.read_bytes(),
                 "atlas_fat32_exchange.py":(ROOT/"Software/tools/atlas_fat32_exchange.py").read_bytes(),
                 "atlasfs.py":(ROOT/"Software/tools/atlasfs.py").read_bytes()}
        content["SHA256SUMS"]="".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name,data in sorted(content.items())).encode()
        with zipfile.ZipFile(a.output,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
            for name,data in sorted(content.items()):
                i=zipfile.ZipInfo(name,(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED
                z.writestr(i,data)
        unpack=d/"unpack"
        with zipfile.ZipFile(a.output) as z:
            assert z.testzip() is None
            z.extractall(unpack)
        for name,data in content.items():assert (unpack/name).read_bytes()==data
        cli=[sys.executable,"atlas_fat32_exchange.py"]
        assert "PCTEXT.TXT" in run(*cli,"list","FAT32.img",cwd=unpack)
        run(*cli,"import","FAT32.img","ATLAS.img","PCTEXT.TXT","ATLAS-IMPORT.img",cwd=unpack)
        run(*cli,"export","ATLAS.img","FAT32.img","HELLO.BAS","FAT32-EXPORT.img",cwd=unpack)
        assert parse_image((unpack/"ATLAS-IMPORT.img").read_bytes()).entries[1].data==pcf.read_bytes()
        assert Fat32Image((unpack/"FAT32-EXPORT.img").read_bytes()).read("HELLO.BAS")==b'PRINT "HELLO FROM ATLAS16"\r\n'
        run(f/"fsck.fat","-n",unpack/"FAT32-EXPORT.img")
        run(m/"mcopy","-i",unpack/"FAT32-EXPORT.img","::HELLO.BAS",unpack/"HELLO-PC.BAS")
        assert (unpack/"HELLO-PC.BAS").read_bytes()==b'PRINT "HELLO FROM ATLAS16"\r\n'
        assert (unpack/"FAT32.img").read_bytes()==content["FAT32.img"] and (unpack/"ATLAS.img").read_bytes()==content["ATLAS.img"]
        print("PASS extracted ZIP, SHA256SUMS, actual CLI import/export and independent FAT32 readback")
        print(a.output, a.output.stat().st_size, hashlib.sha256(a.output.read_bytes()).hexdigest())
if __name__=="__main__":main()
