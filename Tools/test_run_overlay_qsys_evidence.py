"""Extract portable M10 source package; test one-command evidence with fake generator.
No vendor output or FPGA access is represented by these synthetic fixtures.
"""
from pathlib import Path
import tempfile,hashlib,subprocess,sys,zipfile,json,os
from package_overlay_qsys_source import package
from test_review_overlay_qsys_files import make
ROOT=Path(__file__).resolve().parents[1]
def main():
    with tempfile.TemporaryDirectory(prefix="atlas-qsys-evidence-test-") as d:
        r=Path(d);source_zip=r/"source.zip";package(source_zip)
        synthetic=r/"synthetic";make(synthetic)
        def extract(name):
            dest=r/name;dest.mkdir()
            with zipfile.ZipFile(source_zip) as z:z.extractall(dest)
            return dest/"Atlas-16-Overlay-HPS-Source"
        # Simulated generator checks exact invocation and creates only
        # known fixture output; structural reviewer is real, not mocked.
        tool=r/"fake-qsys-generate"
        tool.write_text("#!"+sys.executable+"\n"+
            "import sys,shutil\nfrom pathlib import Path\n"+
            "assert sys.argv[1:]==['atlas_overlay_hps.qsys','--synthesis=VERILOG','--search-path='+str(Path.cwd()/'ip/**/*')+',$'],sys.argv\n"+
            f"src=Path({str(synthetic)!r})\n"+
            "shutil.copytree(src/'atlas_overlay_hps',Path('atlas_overlay_hps'))\n"+
            "shutil.copyfile(src/'atlas_overlay_hps.sopcinfo',Path('atlas_overlay_hps.sopcinfo'))\n"+
            "print('synthetic generation; NOT VENDOR OUTPUT')\n")
        tool.chmod(0o700)
        fail=r/"failing-qsys-generate";fail.write_text("#!"+sys.executable+"\nprint('synthetic failed generation');raise SystemExit(17)\n");fail.chmod(0o700)
        def invoke(top,*args):
            return subprocess.run([sys.executable,str(top/"RUN-QSYS.py"),*args],cwd=r,capture_output=True,text=True,timeout=60)
        def zipcheck(top,status):
            p=top/"Atlas16-Overlay-Qsys-Evidence.zip"
            with zipfile.ZipFile(p) as z:
                assert z.testzip() is None
                names=set(z.namelist());assert all(n.startswith("Atlas16-Overlay-Qsys-Evidence/") for n in names)
                pref="Atlas16-Overlay-Qsys-Evidence/"
                m=json.loads(z.read(pref+"EVIDENCE.json"))
                assert m['status']==status and m['physical_access_allowed'] is False
                seen=set()
                for line in z.read(pref+"SHA256SUMS.txt").decode().splitlines():
                    digest,name=line.split("  ",1);assert hashlib.sha256(z.read(pref+name)).hexdigest()==digest;seen.add(pref+name)
                assert seen==names-{pref+"SHA256SUMS.txt"}
                assert not any(n.lower().endswith((".sof",".rbf",".jic",".pof")) for n in names)
                assert not any("PRIVATE" in n for n in names)
                return m,names
        top=extract("success")
        assert (top/"RUN-QSYS.py").is_file(),"portable one-command runner missing"
        pre=invoke(top,"--qsys-generate",str(tool))
        assert pre.returncode==0 and not (top/"atlas_overlay_hps").exists(),(pre.stdout,pre.stderr)
        assert not (top/"Atlas16-Overlay-Qsys-Evidence.zip").exists()
        (top/"PRIVATE-not-evidence.txt").write_text("outside collection allowlist")
        result=invoke(top,"--generate","--qsys-generate",str(tool))
        assert result.returncode==0,(result.stdout,result.stderr)
        m,names=zipcheck(top,"overlay_generated_review_only")
        assert m['generation_exit_code']==0 and m['review_exit_code']==0
        assert any(n.endswith(".sopcinfo") for n in names) and any("/synthesis/" in n for n in names)
        old=(top/"Atlas16-Overlay-Qsys-Evidence.zip").read_bytes()
        again=invoke(top,"--generate","--qsys-generate",str(tool))
        assert again.returncode!=0 and (top/"Atlas16-Overlay-Qsys-Evidence.zip").read_bytes()==old
        # Failed vendor process still returns a bounded shareable log bundle.
        top=extract("failure");result=invoke(top,"--generate","--qsys-generate",str(fail))
        assert result.returncode!=0
        m,names=zipcheck(top,"generation_failed")
        assert m['generation_exit_code']==17
        with zipfile.ZipFile(top/"Atlas16-Overlay-Qsys-Evidence.zip") as z:
            assert b"synthetic failed generation" in z.read("Atlas16-Overlay-Qsys-Evidence/qsys-generate.log")
        # A manually created generation can be collected without rerunning.
        top=extract("collect")
        import shutil
        shutil.copytree(synthetic/"atlas_overlay_hps",top/"atlas_overlay_hps")
        shutil.copyfile(synthetic/"atlas_overlay_hps.sopcinfo",top/"atlas_overlay_hps.sopcinfo")
        (top/"qsys-generate.log").write_text("synthetic manually generated prior\n")
        result=invoke(top,"--collect-only")
        assert result.returncode==0,(result.stdout,result.stderr)
        m,names=zipcheck(top,"overlay_generated_review_only")
        assert m["generation_exit_code"] is None
        # Mutated source and escaping symlink fail before generation/readback.
        top=extract("mutated");(top/"atlas_overlay_hps.qsys").write_text("modified")
        result=invoke(top,"--generate","--qsys-generate",str(tool))
        assert result.returncode!=0 and not (top/"atlas_overlay_hps").exists()
        # Vendor output that overwrites an input cannot be reviewed
        # as a successful generation. Preserve failure result and log.
        mutator=r/"modifying-qsys-generate"
        mutator.write_text(tool.read_text()+"\nPath('atlas_overlay_hps.qsys').write_text('synthetic vendor modification')\n")
        mutator.chmod(0o700)
        top=extract("changed-during-generation");result=invoke(top,"--generate","--qsys-generate",str(mutator))
        assert result.returncode!=0
        m,names=zipcheck(top,"source_changed")
        assert not m["source_unchanged"] and m["review_exit_code"] is None
        # A symlink directory in the Qsys IP search tree must be
        # rejected even if pathlib does not traverse it.
        top=extract("unsafe-ip");external=r/"outside-ip";external.mkdir()
        (external/"untrusted_hw.tcl").write_text("outside source manifest")
        (top/"ip/outside").symlink_to(external,target_is_directory=True)
        result=invoke(top,"--generate","--qsys-generate",str(tool))
        assert result.returncode!=0 and not (top/"atlas_overlay_hps").exists()
        # Invalid generated output still gets evidence, never success.
        top=extract("bad-generated")
        shutil.copytree(synthetic/"atlas_overlay_hps",top/"atlas_overlay_hps")
        shutil.copyfile(synthetic/"atlas_overlay_hps.sopcinfo",top/"atlas_overlay_hps.sopcinfo")
        (top/"atlas_overlay_hps/synthesis/atlas_overlay_hps.v").write_text("invalid HDL")
        result=invoke(top,"--collect-only")
        assert result.returncode!=0
        m,names=zipcheck(top,"structural_review_failed")
        assert m["review_exit_code"]!=0
        top=extract("unsafe")
        shutil.copytree(synthetic/"atlas_overlay_hps",top/"atlas_overlay_hps")
        shutil.copyfile(synthetic/"atlas_overlay_hps.sopcinfo",top/"atlas_overlay_hps.sopcinfo")
        private=r/"secret.txt";private.write_text("private outside bundle")
        (top/"atlas_overlay_hps/synthesis/unsafe.v").symlink_to(private)
        result=invoke(top,"--collect-only")
        assert result.returncode!=0 and not (top/"Atlas16-Overlay-Qsys-Evidence.zip").exists()
    print("PASS extracted source runner: preflight, exact generation argv, structural review, hashed result ZIP, failure ZIP, existing-output preservation, collection, source mutation and unsafe symlink rejection")
if __name__=="__main__":main()
