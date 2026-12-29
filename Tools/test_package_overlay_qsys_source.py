#!/usr/bin/env python3
"""The source-only handoff is portable; no vendor generation is implied."""
from pathlib import Path
import tempfile,hashlib,subprocess,sys,zipfile,json
from package_overlay_qsys_source import package
from test_review_overlay_qsys_files import make

def main():
 with tempfile.TemporaryDirectory() as td:
  r=Path(td);a=r/'one.zip';b=r/'two.zip';package(a);package(b)
  assert a.read_bytes()==b.read_bytes(),'package not reproducible'
  with zipfile.ZipFile(a) as z:
   assert z.testzip() is None
   names=z.namelist();assert len(names)==len(set(names))
   prefix='Atlas-16-Overlay-HPS-Source/'
   assert all(n.startswith(prefix) and '..' not in Path(n).parts for n in names)
   assert not any(n.lower().endswith(('.sof','.rbf','.jic','.pof')) for n in names)
   sums=z.read(prefix+'SHA256SUMS.txt').decode().splitlines();verified=set()
   for line in sums:
    digest,name=line.split('  ',1);assert hashlib.sha256(z.read(prefix+name)).hexdigest()==digest;verified.add(prefix+name)
   assert verified==set(names)-{prefix+'SHA256SUMS.txt'}
   z.extractall(r)
  top=r/'Atlas-16-Overlay-HPS-Source'
  manifest=json.loads((top/'atlas_overlay_hps_source.json').read_text())
  assert manifest['physical_access_allowed'] is False
  assert 'NOT GENERATED' in (top/'START-HIER.txt').read_text()
  reviewer=top/'review-tools/Tools/review_overlay_qsys_files.py'
  # Packaged reviewer must not accept the source-only directory as generated.
  before=subprocess.run([sys.executable,str(reviewer),str(top)],capture_output=True,text=True)
  assert before.returncode and 'generated metadata or HDL missing' in before.stderr,(before.stdout,before.stderr)
  # Verify that the independent copied reviewer operates without the repo.
  generated=r/'synthetic';make(generated)
  result=subprocess.run([sys.executable,str(reviewer),str(generated)],capture_output=True,text=True,check=True)
  # Source regeneration logs precede JSON; the last JSON is the verdict.
  outcome=json.loads(result.stdout[result.stdout.rfind('\n{')+1:])
  assert outcome['status']=='overlay_generated_review_only' and outcome['physical_access_allowed'] is False
  try:package(a)
  except FileExistsError:pass
  else:raise AssertionError('package overwrites user file')
  print(f'PASS portable deterministic source-only package, {len(names)} files, extracted reviewer rejects missing generated data')
if __name__=='__main__':main()
