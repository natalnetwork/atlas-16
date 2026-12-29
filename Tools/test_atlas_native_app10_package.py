"""Exact SDK0.10 package: real guest native language, save/remount, regressions."""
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
            assert len(z.namelist())==98 and len(set(z.namelist()))==98
            assert all(n.startswith("Atlas-Native-App-SDK-0.10/") and ".." not in Path(n).parts for n in z.namelist())
            z.extractall(target)
        d=target/"Atlas-Native-App-SDK-0.10"
        for line in (d/"SHA256SUMS.txt").read_text().splitlines():
            sha,n=line.split("  ",1);assert hashlib.sha256((d/n).read_bytes()).hexdigest()==sha
        with fitz.open(d/"Handbuch/AtlasBASIC-Programmierhandbuch.pdf") as pdf:
            assert len(pdf)==11 and all(len(page.get_text())>600 for page in pdf),len(pdf)
            assert "Native FOR-Schleifen" in pdf[-1].get_text()
        html=d/"Atlas16-Native-Editor-Runtime-0.16.html";sim=ROOT/"Software/simulator";image=d/"APPS10.IMG"
        original=image.read_bytes()
        files={e.name:e.data for e in parse_image(original).entries}
        for name in ("FORDEMO.BAS","FORZERO.BAS","LITERAL.BAS","STRBAD.BAS","LASTEMPTY.BAS"):assert files[name]==(d/"examples"/name).read_bytes()
        subprocess.run(["node",str(sim/"test_sdk10_native_language.cjs"),str(html),str(image)],check=True)
        new=d/"new.img";replacement=d/"replace.img"
        subprocess.run(["node",str(sim/"test_atlasfs_copy_ui.cjs"),str(html),str(image),str(new),str(replacement),"native-language"],check=True)
        text=b'PRINT "HELLO ATLAS16"\nFOR A=1 TO 3\n  PRINT A*2\nNEXT A\nEXIT A\n'
        assert new.read_bytes()==build_image({**files,"NEW.BAS":text})
        assert replacement.read_bytes()==build_image({**files,"COUNT.BAS":text})
        for i,name in ((new,"NEW.BAS"),(replacement,"COUNT.BAS"),(image,"missing")):
            subprocess.run(["node",str(sim/"test_sdk09_copy_remount.cjs"),str(html),str(i),name,"native-language"],check=True)
        (d/"NEW.BAS").write_bytes(text)
        subprocess.run([sys.executable,"sdk/atlasfs.py","copy","APPS10.IMG","CLI.IMG","NEW.BAS=NEW.BAS"],cwd=d,check=True)
        assert (d/"CLI.IMG").read_bytes()==new.read_bytes()
        assert image.read_bytes()==original
        subprocess.run(["node",str(sim/"test_sdk07_programs.cjs"),str(html),str(image),"sample","sdk08","32572"],check=True)
        subprocess.run(["node",str(sim/"test_sdk06_editor_core.cjs"),str(html),str(image),"sdk08","32572"],check=True)
        # Exact packaged PC compiler remains capable of the APP language.
        subprocess.run([sys.executable,"sdk/atlas_basic.py","--app","examples/CALC.BAS","CALC.ATX3"],cwd=d,check=True)
        assert (d/"CALC.ATX3").read_bytes()==files["CALC.ATX"]
        print("PASS exact SDK0.10 ZIP, 98 digests/files, manual, native language, editor copy/remount, prior SDK/APP regression")
if __name__=="__main__":main()
