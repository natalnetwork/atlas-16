"""Regular-image CLI exchange and exclusive new-copy publication."""
import argparse,hashlib,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
from atlasfs import build_image,parse_image
from atlas_fat32_exchange import Fat32Image
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--mtools",required=True,type=Path);p.add_argument("--dosfstools",required=True,type=Path);a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);fat=d/"FAT32.img";atlas=d/"ATLAS.img";source=d/"PC.TXT"
        with fat.open("wb") as f:f.truncate(64*1024*1024)
        subprocess.run([a.dosfstools/"mkfs.fat","-F","32","-s","1","-f","2",fat],check=True,capture_output=True)
        source.write_bytes(b"test from PC")
        subprocess.run([a.mtools/"mcopy","-i",fat,source,"::PC.TXT"],check=True,capture_output=True)
        atlas.write_bytes(build_image({"HELLO.BAS":b'PRINT "HELLO"\n'}))
        original={x:hashlib.sha256(x.read_bytes()).digest() for x in (fat,atlas)}
        base=[sys.executable,str(ROOT/"Software/tools/atlas_fat32_exchange.py")]
        def run(*args,ok=True):
            r=subprocess.run(base+list(map(str,args)),capture_output=True,text=True,timeout=60)
            assert (r.returncode==0)==ok,(r.returncode,r.stdout,r.stderr)
            return r
        listing=run("list",fat);assert "PC.TXT" in listing.stdout
        out_a=d/"IMPORTED.img";out_f=d/"EXPORTED.img"
        run("import",fat,atlas,"PC.TXT",out_a)
        assert {e.name:e.data for e in parse_image(out_a.read_bytes()).entries}=={"HELLO.BAS":b'PRINT "HELLO"\n',"PC.TXT":b"test from PC"}
        run("export",atlas,fat,"HELLO.BAS",out_f)
        subprocess.run([a.dosfstools/"fsck.fat","-n",out_f],check=True,capture_output=True)
        extracted=d/"EXTRACTED.BAS";subprocess.run([a.mtools/"mcopy","-i",out_f,"::HELLO.BAS",extracted],check=True,capture_output=True)
        assert extracted.read_bytes()==b'PRINT "HELLO"\n' and Fat32Image(out_f.read_bytes()).read("PC.TXT")==source.read_bytes()
        old=out_f.read_bytes()
        run("export",atlas,fat,"HELLO.BAS",out_f,ok=False);assert out_f.read_bytes()==old
        symlink=d/"alias.img";symlink.symlink_to(out_f);run("export",atlas,fat,"HELLO.BAS",symlink,ok=False)
        run("list",symlink,ok=False)
        fifo=d/"not-an-image";os.mkfifo(fifo);run("list",fifo,ok=False)
        run("export",atlas,fat,"HELLO.BAS",fat,ok=False)
        assert all(hashlib.sha256(x.read_bytes()).digest()==h for x,h in original.items())
        assert not list(d.glob(".fat32-copy-*"))
        print("PASS CLI list/import/export, external FAT32 readback, duplicate/symlink/FIFO/source refusal")
if __name__=="__main__":main()
