"""Synthetic FIT/STA handoff: no actual Quartus, assembler or hardware."""
import hashlib,os,subprocess,tempfile,zipfile
from pathlib import Path
from package_atlas_afsm_fit import package
from test_review_atlas_afsm_map_evidence import sample,make_evidence,make_kit,REV
def sha(x):return hashlib.sha256(x).hexdigest()
def main():
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);kit=d/"map.zip";ev=d/"map.tar.gz";fit=d/"fit.zip"
        rows=sample();source=b"rtl source fixture\n";qsys=b"generated interface fixture\n"
        rows["SOURCE-SHA256SUMS"]=f"{sha(source)}  rtl.sv\n".encode()
        rows["QSYS-SHA256SUMS"]=f"{sha(qsys)}  qsys.v\n".encode()
        make_kit(kit,rows);make_evidence(ev,rows)
        package(ev,kit,fit)
        with zipfile.ZipFile(fit) as z:
            assert all(not n.endswith((".sof",".rbf",".v",".sv")) for n in z.namelist())
            z.extractall(d)
        script=d/"Atlas16-AFSM-Fit"/"fit.sh"
        def project(name):
            w=d/name;(w/"qsys").mkdir(parents=True);(w/"output_files_AFSM_MAP").mkdir()
            (w/"rtl.sv").write_bytes(source);(w/"qsys/qsys.v").write_bytes(qsys)
            for k,v in rows.items():
                dest=w/"output_files_AFSM_MAP"/k if k.startswith(REV+".") else w/k
                dest.write_bytes(v)
            return w
        def fake(name,rc):
            file=d/name
            file.write_text("#!/usr/bin/env bash\nset -eu\n[[ \"$*\" == '--read_settings_files=on --write_settings_files=off atlas_afsm_map -c atlas_afsm_map' || \"$*\" == 'atlas_afsm_map -c atlas_afsm_map' ]]\n"+
              (f"touch FIT_EXECUTED\nprintf 'fixture' > output_files_AFSM_MAP/{REV}.fit.summary\n" if name=="quartus_fit" else f"touch STA_EXECUTED\nprintf 'fixture' > output_files_AFSM_MAP/{REV}.sta.summary\n")+
              f"exit {rc}\n")
            file.chmod(0o755);return file
        for fit_rc,sta_rc in ((0,0),(7,0),(0,9)):
            w=project(f"run-{fit_rc}-{sta_rc}")
            env={**os.environ,"QUARTUS_FIT":str(fake("quartus_fit",fit_rc)),"QUARTUS_STA":str(fake("quartus_sta",sta_rc))}
            proc=subprocess.run(["bash",str(script),str(w)],env=env,capture_output=True,text=True)
            assert proc.returncode==(fit_rc or sta_rc),(proc.returncode,proc.stdout,proc.stderr)
            assert (w/"FIT_EXECUTED").exists() and (w/"STA_EXECUTED").exists()==(fit_rc==0)
            out=w/"Atlas16-AFSM-Fit-Evidence.tar.gz";assert out.is_file()
            before=sha(out.read_bytes());proc=subprocess.run(["bash",str(script),str(w)],env=env,capture_output=True,text=True)
            assert proc.returncode!=0 and sha(out.read_bytes())==before
            print("PASS fake fit/STA",fit_rc,sta_rc,"no overwrite")
        for changed in ("rtl.sv","qsys/qsys.v","map.log","SOURCE-SHA256SUMS"):
            w=project("bad-"+changed.replace("/","_"));(w/changed).write_text("wrong")
            proc=subprocess.run(["bash",str(script),str(w)],env=env,capture_output=True,text=True)
            assert proc.returncode!=0 and not (w/"FIT_EXECUTED").exists(),changed
            print("PASS altered input refused",changed)
        make_evidence(ev,sample(False));make_kit(kit,sample(False))
        try:package(ev,kit,d/"must-not-exist.zip")
        except ValueError:pass
        else:raise AssertionError("failed Map allowed fit")
        print("PASS failed Map blocked")
if __name__=="__main__":main()
