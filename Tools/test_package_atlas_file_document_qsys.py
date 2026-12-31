"""Exact source-only archive and synthetic generation/collection helper."""
import os,subprocess,tarfile,tempfile,zipfile
from pathlib import Path
from package_atlas_file_document_qsys import package
def main():
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);a=d/"a.zip";b=d/"b.zip";package(a);package(b);assert a.read_bytes()==b.read_bytes()
        with zipfile.ZipFile(a) as z:
            assert z.testzip() is None and not any(n.endswith((".sof",".rbf",".qsf",".qpf")) for n in z.namelist())
            z.extractall(d/"one");z.extractall(d/"two");z.extractall(d/"three")
        fake=d/"fake-generate";fake.write_text(r'''#!/bin/bash
set -e
[[ "$#" == 3 && "$1" == atlas_file_document_hps.qsys && "$2" == --synthesis=VERILOG ]]
[[ "$3" == "--search-path=$PWD/ip/**/*,\$" ]]
mkdir -p atlas_file_document_hps/synthesis
echo synthetic > atlas_file_document_hps/synthesis/atlas_file_document_hps.v
echo "synthetic generator only"
exit "${MOCK_EXIT:-0}"
''');fake.chmod(0o755)
        def run(name,expected,extra=None):
            p=d/name/"Atlas16-Document-Qsys"
            r=subprocess.run(["bash","generate.sh"],cwd=p,env=dict(os.environ,QSYS_GENERATE=str(fake),**(extra or {})),
                             capture_output=True,text=True,timeout=10)
            assert r.returncode==expected,(r.returncode,r.stdout,r.stderr)
            return p
        one=run("one",0)
        e=one/"Atlas16-Document-Qsys-Evidence.tar.gz"
        with tarfile.open(e) as t:
            assert "./qsys-generate.log" in t.getnames() and "./atlas_file_document_hps/synthesis/atlas_file_document_hps.v" in t.getnames()
            assert t.extractfile("./qsys-generate.exit-code").read()==b"0\n"
        old=e.read_bytes();run("one",2);assert e.read_bytes()==old
        two=run("two",17,{"MOCK_EXIT":"17"})
        with tarfile.open(two/"Atlas16-Document-Qsys-Evidence.tar.gz") as t:assert t.extractfile("./qsys-generate.exit-code").read()==b"17\n"
        src=d/"three"/"Atlas16-Document-Qsys"/"source"/"atlas_file_document_hps.qsys";src.write_bytes(src.read_bytes()+b"\n")
        three=run("three",2);assert not (three/"Atlas16-Document-Qsys-Evidence.tar.gz").exists()
        print("PASS deterministic source-only package, successful/failed evidence collection, overwrite and drift denied")
if __name__=="__main__":main()
