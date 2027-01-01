"""Review bounded combined evidence, using actual Map and no invented Fit."""
import argparse,io,tarfile,tempfile
from pathlib import Path
from review_atlas_document_v4_rebuild_fit import review,MAP,FIT

def main():
 p=argparse.ArgumentParser();p.add_argument('map_archive',type=Path);p.add_argument('kit',type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  target=Path(td)/'combined.tar.gz'
  def archive(rows):
   with tarfile.open(target,'w:gz') as t:
    for n,b in rows:
     m=tarfile.TarInfo(n);m.size=len(b);t.addfile(m,io.BytesIO(b))
  archive([('gate.log',b'PASS\n'),(MAP,a.map_archive.read_bytes())]);r=review(target,a.kit);assert r['map']['fit_candidate'] and not r['physical_access_allowed'] and 'fit' not in r
  archive([('gate.log',b'Map failed\n')]);assert review(target,a.kit)['status']=='no_map_report'
  for rows in ([('gate.log',b'1'),(FIT,b'not allowed')],[('gate.log',b'1'),('../escape',b'oops')],[('gate.log',b'1'),('gate.log',b'2')]):
   archive(rows)
   try:review(target,a.kit)
   except ValueError:pass
   else:raise AssertionError('bad combined packet accepted')
  print('PASS 2 combined evidence observations and 3 malformed packets rejected')
if __name__=='__main__':main()
