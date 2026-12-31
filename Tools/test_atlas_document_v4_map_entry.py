"""Run exact delivered shell entry against fake Map; no real Quartus."""
import argparse,hashlib,os,subprocess,tarfile,tempfile,zipfile
from pathlib import Path
from package_atlas_document_v4_map import NAME,NAME_R2,REV,OUTDIR
def main():
 p=argparse.ArgumentParser();p.add_argument('kit',type=Path);p.add_argument('qsys_archive',type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);fake=d/'fake-map'
  fake.write_text(f'''#!/usr/bin/env bash
set -eu
[[ "$#" == 5 && "$1" == --read_settings_files=on && "$2" == --write_settings_files=off && "$3" == {REV} && "$4" == -c && "$5" == {REV} ]]
mkdir -p {OUTDIR} hps_isw_handoff/hps_0
echo synthetic > {OUTDIR}/{REV}.map.summary
echo synthetic > {OUTDIR}/{REV}.map.rpt
echo synthetic > hps_isw_handoff/hps_0/sequencer_auto.h
if [[ "$MOCK_CHANGE" == 1 ]]; then echo changed >> {REV}.qsf; fi
exit "$MOCK_EXIT"
''');fake.chmod(0o700)
  with zipfile.ZipFile(a.kit) as z:base=z.namelist()[0].split('/')[0]
  assert base in (NAME,NAME_R2)
  for n,code,change in [('success',0,0),('failure',7,0),('changed',0,1)]:
   r=d/n;r.mkdir()
   with zipfile.ZipFile(a.kit) as z:z.extractall(r) # own generated, exact kit
   project=r/base
   env=os.environ.copy();env.update(QUARTUS_MAP=str(fake),MOCK_EXIT=str(code),MOCK_CHANGE=str(change))
   j=subprocess.run(['bash','synth.sh',str(a.qsys_archive.resolve())],cwd=project,env=env,capture_output=True,text=True,timeout=60)
   assert j.returncode==code,(n,j.returncode,j.stdout[-1000:],j.stderr)
   archive=project/(base+'-Evidence.tar.gz');assert archive.is_file()
   with tarfile.open(archive) as t:
    data={m.name.removeprefix('./'):t.extractfile(m).read() for m in t if m.isfile()}
   assert data['map.exit-code'].strip()==str(code).encode()
   assert data['post-source-check.exit-code'].strip()==str(change).encode()
   assert data['post-qsys-check.exit-code'].strip()==b'0'
   assert data[REV+'.map.summary']==b'synthetic\n' and data['handoff/sequencer_auto.h']==b'synthetic\n'
   assert not any(x.endswith(('.sof','.rbf')) for x in data)
   second=subprocess.run(['bash','synth.sh',str(a.qsys_archive.resolve())],cwd=project,env=env,capture_output=True,text=True,timeout=10)
   assert second.returncode==2
   print('PASS actual ZIP entry (mock Quartus)',n,'exit',code,'source drift',change)
if __name__=='__main__':main()
