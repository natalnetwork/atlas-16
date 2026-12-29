"""Cross-language native image-copy codec against the Python AtlasFS v1 reference."""
from pathlib import Path
import tempfile,subprocess,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
from atlasfs import build_image
def main():
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)
        files={"A.TXT":b"abc","EMPTY.BAS":b"","DATA.ATX":bytes(range(256))*2+b"odd","Z.BIN":b"\x00\xff"}
        for n in range(20):files[f"F{n:02}.TXT"]=bytes([n])*((n*17)%700)
        (p/"original.img").write_bytes(build_image(files))
        (p/"expected.img").write_bytes(build_image({**files,"EDITED.BAS":b"PRINT 42\n"}))
        (p/"updated.img").write_bytes(build_image({**files,"A.TXT":b"x"}))
        (p/"full.img").write_bytes(build_image({f"F{i:03}.TXT":b"" for i in range(256)}))
        (p/"large.img").write_bytes(build_image({"BIG.BIN":b"Z"*((32767-2)*512)}))
        subprocess.run(["node",str(ROOT/"Software/simulator/test_atlasfs_copy.cjs"),*[str(p/f"{name}.img") for name in ("original","expected","updated","full","large")]],check=True)
if __name__=="__main__":main()
