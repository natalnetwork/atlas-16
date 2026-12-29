"""Exact Writer SDK0.11 package, real guest, raster/PDF/copy and BASIC regression."""
import argparse,hashlib,subprocess,sys,tempfile,zipfile
from pathlib import Path
import fitz
from PIL import Image
from atlas_writer_print import pdf
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
from atlasfs import parse_image,build_image
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("zip",type=Path);a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        target=Path(td)
        with zipfile.ZipFile(a.zip) as z:
            assert z.testzip() is None
            assert len(z.namelist())==106 and len(set(z.namelist()))==106
            assert all(n.startswith("Atlas-Native-App-SDK-0.11/") and ".." not in Path(n).parts for n in z.namelist())
            z.extractall(target)
        d=target/"Atlas-Native-App-SDK-0.11"
        for line in (d/"SHA256SUMS.txt").read_text().splitlines():
            sha,n=line.split("  ",1);assert hashlib.sha256((d/n).read_bytes()).hexdigest()==sha
        with fitz.open(d/"Handbuch/AtlasBASIC-Programmierhandbuch.pdf") as doc:
            assert len(doc)==11 and all(len(p.get_text())>600 for p in doc)
        with fitz.open(d/"Handbuch/AtlasWriter-Handbuch.pdf") as doc:
            assert len(doc)==2 and all(len(p.get_text())>400 for p in doc)
            assert "A4-PDF" in doc[1].get_text()
        html=d/"Atlas16-Native-Editor-Runtime-0.17.html";sim=ROOT/"Software/simulator";image=d/"APPS11.IMG"
        original=image.read_bytes();files={e.name:e.data for e in parse_image(original).entries}
        assert files["LETTER.TXT"]==(d/"examples/LETTER.TXT").read_bytes()
        assert files["WRITER.ATX"]==(d/"programs/WRITER.ATX").read_bytes()
        subprocess.run(["node",str(sim/"test_native_writer.cjs"),str(html),str(image)],check=True)
        letter=d/"letter.pdf";text=d/"letter.txt";copy=d/"copy.img";shot=d/"screen.ppm"
        subprocess.run(["node",str(sim/"test_native_writer_ui.cjs"),str(html),str(image),str(letter),str(text),str(copy),str(shot)],check=True)
        expected=b"Dear Reader,\nA letter from Atlas16.\nRegards"
        assert text.read_bytes()==expected
        assert letter.read_bytes()==pdf(expected.decode(),files["ATLAS.FNT"])==(d/"Handbuch/AtlasWriter-Beispiel.pdf").read_bytes()
        assert copy.read_bytes()==build_image({**files,"NEW.TXT":expected})
        assert Image.open(shot).tobytes()==Image.open(d/"Handbuch/AtlasWriter.png").tobytes()
        subprocess.run(["node",str(sim/"test_native_writer.cjs"),str(html),str(copy),"copy"],check=True)
        # Exact candidate legacy language/copy tests.
        subprocess.run(["node",str(sim/"test_sdk10_native_language.cjs"),str(html),str(image),"32728"],check=True)
        subprocess.run(["node",str(sim/"test_sdk07_programs.cjs"),str(html),str(image),"sample","sdk08","32728"],check=True)
        subprocess.run(["node",str(sim/"test_sdk06_editor_core.cjs"),str(html),str(image),"sdk08","32728"],check=True)
        new=d/"new-basic.img";replacement=d/"replace-basic.img"
        subprocess.run(["node",str(sim/"test_atlasfs_copy_ui.cjs"),str(html),str(image),str(new),str(replacement),"native-language"],check=True)
        subprocess.run(["node",str(sim/"test_sdk09_copy_remount.cjs"),str(html),str(new),"NEW.BAS","native-language","32728"],check=True)
        assert image.read_bytes()==original
        subprocess.run([sys.executable,"sdk/atlas_basic.py","--app","examples/CALC.BAS","CALC.ATX3"],cwd=d,check=True)
        assert (d/"CALC.ATX3").read_bytes()==files["CALC.ATX"]
        print("PASS exact SDK0.11 ZIP, 106 entries, Writer PDF/pixel and copy/reopen, both manuals and prior BASIC/APP regressions")
if __name__=="__main__":main()
