"""Reopen SDK0.6, validate digests and setup rebuild; run packaged core."""
import argparse,hashlib,subprocess,sys,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("zip",type=Path);a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        target=Path(td)
        with zipfile.ZipFile(a.zip) as z:
            assert z.testzip() is None
            assert all(n.startswith("Atlas-Native-App-SDK-0.6/") and ".." not in Path(n).parts for n in z.namelist())
            z.extractall(target)
        d=target/"Atlas-Native-App-SDK-0.6"
        for line in (d/"SHA256SUMS.txt").read_text().splitlines():
            sha,n=line.split("  ",1);assert hashlib.sha256((d/n).read_bytes()).hexdigest()==sha
        subprocess.run([sys.executable,"editor-tools/atlas_editor_setup_pack.py","atlas_edit_languages.json","REBUILT","--resident"],cwd=d,check=True)
        for f in (d/"REBUILT").iterdir():assert f.read_bytes()==(d/"editor-setup"/f.name).read_bytes()
        html=d/"Atlas16-Native-Editor-Runtime-0.12.html"
        subprocess.run(["node",str(ROOT/"Software/simulator/test_sdk06_editor_core.cjs"),str(html),str(d/"APPS06.IMG")],check=True)
        (d/"MEINPROG.BAS").write_text('APP BOTH\nDRAW TEXT\n  LABEL 0, 0, "Hallo Atlas16"\nENDDRAW\nDRAW GUI\n  LABEL 12, 12, "Hallo Atlas16"\nENDDRAW\n')
        (d/"MEIN.BAS").write_text("\n"*200+"A=0\nWHILE A<3\nPRINT A*2\nA=A+1\nWEND\nEXIT 7\n")
        subprocess.run([sys.executable,"sdk/atlas_basic.py","--app","MEINPROG.BAS","MEINPROG.ATX3"],cwd=d,check=True)
        (d/"EMPTY").write_text("x")
        args=[sys.executable,"sdk/atlasfs.py","pack","MEIN.IMG","MEIN.BAS=MEIN.BAS","MEINPROG.ATX=MEINPROG.ATX3","ATLAS.FNT=ATLAS.FNT"]+[f"F{i:03}=EMPTY" for i in range(125)]
        subprocess.run(args,cwd=d,check=True)
        subprocess.run(["node",str(ROOT/"Software/simulator/test_sdk051_core.cjs"),str(html),str(d/"MEIN.IMG"),"editor"],check=True,timeout=300)
if __name__=="__main__":main()
