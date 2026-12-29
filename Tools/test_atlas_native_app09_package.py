"""Exact SDK0.9 archive: copy, new guest mount, CLI and prior regression."""
import argparse,hashlib,subprocess,sys,tempfile,zipfile
from pathlib import Path
import fitz
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
from atlasfs import parse_image,build_image
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("zip",type=Path);a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        target=Path(td)
        with zipfile.ZipFile(a.zip) as z:
            assert z.testzip() is None
            assert len(z.namelist())==len(set(z.namelist())) and all(n.startswith("Atlas-Native-App-SDK-0.9/") and ".." not in Path(n).parts for n in z.namelist())
            z.extractall(target)
        d=target/"Atlas-Native-App-SDK-0.9"
        for line in (d/"SHA256SUMS.txt").read_text().splitlines():
            sha,n=line.split("  ",1);assert hashlib.sha256((d/n).read_bytes()).hexdigest()==sha
        with fitz.open(d/"Handbuch/AtlasBASIC-Programmierhandbuch.pdf") as pdf:
            assert len(pdf)==10 and all(len(page.get_text())>600 for page in pdf)
            assert "Abbild" in pdf[-1].get_text()
        html=d/"Atlas16-Native-Editor-Runtime-0.15.html";sim=ROOT/"Software/simulator";image=d/"APPS09.IMG"
        original=image.read_bytes()
        new=d/"new.img";replacement=d/"replace.img"
        subprocess.run(["node",str(sim/"test_atlasfs_copy_ui.cjs"),str(html),str(image),str(new),str(replacement)],check=True)
        files={e.name:e.data for e in parse_image(original).entries}
        assert new.read_bytes()==build_image({**files,"NEW.BAS":b"PRINT 42\n"})
        assert replacement.read_bytes()==build_image({**files,"COUNT.BAS":b"PRINT 42\n"})
        for i,name in ((new,"NEW.BAS"),(replacement,"COUNT.BAS"),(image,"missing")):
            subprocess.run(["node",str(sim/"test_sdk09_copy_remount.cjs"),str(html),str(i),name],check=True)
        (d/"NEW.BAS").write_bytes(b"PRINT 42\n")
        subprocess.run([sys.executable,"sdk/atlasfs.py","copy","APPS09.IMG","CLI.IMG","NEW.BAS=NEW.BAS"],cwd=d,check=True)
        assert (d/"CLI.IMG").read_bytes()==new.read_bytes()
        assert image.read_bytes()==original
        subprocess.run(["node",str(sim/"test_sdk07_programs.cjs"),str(html),str(image),"sample","sdk08"],check=True)
        subprocess.run(["node",str(sim/"test_sdk06_editor_core.cjs"),str(html),str(image),"sdk08"],check=True)
        print("PASS exact SDK0.9 ZIP, all hashes, manual, copy UI, guest remount, CLI and prior native regressions")
if __name__=="__main__":main()
