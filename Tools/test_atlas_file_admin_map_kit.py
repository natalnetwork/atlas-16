"""Exercise the actual private AFSM map-kit entry point with a fake Quartus.
Consumes an owner-generated source tree; no actual Quartus or hardware
operation. The archive and generated input are never public fixtures.
"""
import argparse,hashlib,os,shutil,subprocess,tarfile,tempfile,zipfile
from pathlib import Path
from package_atlas_file_admin_map import NAME,MODULE
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("zip",type=Path);p.add_argument("source",type=Path);a=p.parse_args()
    src=a.source.resolve(strict=True);z=a.zip.resolve(strict=True)
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        def setup(label,rc):
            dest=d/label;dest.mkdir()
            with zipfile.ZipFile(z) as f:
                # The input is the task's just-created kit, not user archive.
                assert all(n.startswith(NAME+"/") and ".." not in Path(n).parts for n in f.namelist())
                f.extractall(dest)
            w=dest/NAME;fake=dest/"quartus_map"
            fake.write_text("#!/usr/bin/env bash\nset -eu\n[[ \"$*\" == '--read_settings_files=on --write_settings_files=off atlas_afsm_map -c atlas_afsm_map' ]]\ntouch WAS_EXECUTED\nmkdir output_files_AFSM_MAP\necho 'fixture map report' > output_files_AFSM_MAP/atlas_afsm_map.map.rpt\necho 'fixture summary' > output_files_AFSM_MAP/atlas_afsm_map.map.summary\nexit "+str(rc)+"\n")
            fake.chmod(0o755)
            return w,{**os.environ,"QUARTUS_MAP":str(fake)}
        for rc in (0,7):
            w,env=setup(str(rc),rc)
            run=subprocess.run(["bash","synth.sh",str(src)],cwd=w,env=env,capture_output=True,text=True)
            assert run.returncode==rc,(rc,run.stdout[-2000:],run.stderr)
            archive=w/"Atlas16-AFSM-Map-Evidence.tar.gz"
            with tarfile.open(archive) as t:
                assert set(["./atlas_afsm_map.map.rpt","./atlas_afsm_map.map.summary"])<=set(t.getnames())
                assert t.extractfile("./map.exit-code").read().strip()==str(rc).encode()
            before=hashlib.sha256(archive.read_bytes()).digest()
            again=subprocess.run(["bash","synth.sh",str(src)],cwd=w,env=env,capture_output=True,text=True)
            assert again.returncode!=0 and hashlib.sha256(archive.read_bytes()).digest()==before
            print("PASS fake map exit",rc,"exact evidence archive, no overwrite")
        for label in ("missing","changed","symlink"):
            w,env=setup(label,0);bad=d/("input-"+label);bad.mkdir()
            if label!="missing":
                shutil.copytree(src,bad,dirs_exist_ok=True)
                q=bad/(MODULE+".qsys")
                if label=="changed":q.write_bytes(q.read_bytes()+b"\n")
                else:q.unlink();q.symlink_to(src/q.name)
            run=subprocess.run(["bash","synth.sh",str(bad)],cwd=w,env=env,capture_output=True,text=True)
            assert run.returncode!=0 and not (w/"WAS_EXECUTED").exists() and not (w/"qsys").exists(),label
            print("PASS",label,"source blocks before map invocation")
if __name__=="__main__":main()
