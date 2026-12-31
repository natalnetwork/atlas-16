"""Bounded input archive copy tests; no extraction of undesired members."""
import hashlib,io,tarfile,tempfile,os
from pathlib import Path
from copy_atlas_document_qsys import copy

def reject(fn):
 try:fn()
 except (ValueError,OSError,tarfile.TarError):return
 raise AssertionError('unsafe input accepted')
def main():
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);m=d/'SHA';payload=b'exact generated data';digest=hashlib.sha256(payload).hexdigest()
  m.write_text(digest+'  ip/a.sv\n')
  def archive(name,entries):
   f=d/(name+'.tar.gz')
   with tarfile.open(f,'w:gz') as t:
    for n,b,kind in entries:
     i=tarfile.TarInfo(n)
     if kind=='symlink':i.type=tarfile.SYMTYPE;i.linkname='outside';t.addfile(i)
     elif kind=='hardlink':i.type=tarfile.LNKTYPE;i.linkname='outside';t.addfile(i)
     else:i.size=len(b);t.addfile(i,io.BytesIO(b))
   return f
  good=archive('good',[('./ip/a.sv',payload,'file'),('private.txt',b'not copied','file')])
  assert copy(good,d/'dst',m)==1 and (d/'dst/ip/a.sv').read_bytes()==payload
  assert not (d/'dst/private.txt').exists()
  for name,entries in (
   ('wrong',[('ip/a.sv',b'wrong','file')]),('missing',[('other',payload,'file')]),
   ('traversal',[('ip/a.sv',payload,'file'),('../escape',b'x','file')]),
   ('absolute',[('ip/a.sv',payload,'file'),('/escape',b'x','file')]),
   ('duplicate',[('ip/a.sv',payload,'file'),('./ip/a.sv',payload,'file')]),
   ('symlink',[('ip/a.sv',payload,'file'),('other',b'','symlink')]),
   ('hardlink',[('ip/a.sv',payload,'file'),('other',b'','hardlink')])):
   reject(lambda:copy(archive(name,entries),d/(name+'-dst'),m));assert not (d/(name+'-dst')).exists()
  reject(lambda:copy(good,d/'dst',m))
  source=d/'source';(source/'ip').mkdir(parents=True);(source/'ip/a.sv').write_bytes(payload)
  assert copy(source,d/'dst2',m)==1
  (source/'ip/a.sv').unlink();(source/'ip/a.sv').symlink_to(d/'dst/ip/a.sv')
  reject(lambda:copy(source,d/'link-dst',m))
  bad=d/'bad-sha';bad.write_text(digest+'  ../outside\n');reject(lambda:copy(good,d/'bad-dst',bad))
 print('PASS 10 bad Qsys copy inputs rejected, exact selected archive/directory copy')
if __name__=='__main__':main()
