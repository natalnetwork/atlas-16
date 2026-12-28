"""Build package, exercise extracted compilers and validate immutable SDK disk."""
import tempfile,subprocess,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
from atlasfs import parse_image
from atlas_program import run
from package_atlas_sdk02 import package
def main():
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);a=p/"one.zip";b=p/"two.zip"
        assert package(a)==package(b) and a.read_bytes()==b.read_bytes()
        with zipfile.ZipFile(a) as z:
            assert z.testzip() is None
            assert all(n.startswith("Atlas-SDK-0.2/") and ".." not in n.split("/") for n in z.namelist())
            z.extractall(p/"extract")
        root=p/"extract/Atlas-SDK-0.2";sdk=root/"sdk";image=root/"SDK02.IMG"
        entries={e.name:e.data for e in parse_image(image.read_bytes()).entries}
        assert set(entries)=={"HELLO.ATX","LOOPDEMO.ATX","NUMDEMO.ATX","JACK.ATX"}
        for name,expect in [("HELLO.ATX",b"HELLO ATLAS16\n"),("LOOPDEMO.ATX",b"12345\n"),("NUMDEMO.ATX",b"-32768\n32768\n"),("JACK.ATX",b"12345\n")]:
            result=run(entries[name],api=True);assert result.value==42 and result.output==expect
        for compiler,file in [("atlas_basic.py","LOOPDEMO.BAS"),("atlas_python.py","LOOPDEMO.py"),("atlas_c.py","LOOPDEMO.c")]:
            dest=p/(compiler+".ATX")
            subprocess.run([sys.executable,str(sdk/compiler),str(sdk/file),str(dest)],check=True)
            assert dest.read_bytes()==entries["LOOPDEMO.ATX"]
            assert subprocess.run([sys.executable,str(sdk/compiler),str(sdk/file),str(dest)],capture_output=True).returncode==2
        jdest=p/"jack.ATX"
        subprocess.run([sys.executable,str(sdk/"atlas_jack.py"),str(sdk/"LOOPDEMO.jack"),str(jdest)],check=True)
        assert jdest.read_bytes()==entries["JACK.ATX"]
        assert (root/"Atlas-16-OS-Runtime-0.8-Exchange.html").read_bytes()==(ROOT/"Software/simulator/Atlas-16-OS-Runtime-0.8-Exchange.html").read_bytes()
        print("PASS deterministic extracted SDK 0.2 ZIP, four actual CLI compilers, disk entries and outputs")
if __name__=="__main__":main()
