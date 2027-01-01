"""Refuse malformed evidence; a failed Map never yields physical approval."""
import io,tarfile,tempfile,zipfile
from pathlib import Path
from package_atlas_rom720 import package,NAME
from review_atlas_rom720_fit import review
def main():
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);kit=d/'kit.zip';archive=d/'e.tar.gz';package(kit)
  with zipfile.ZipFile(kit) as z:
   rows={name:z.read(NAME+'/'+name) for name in ('SOURCE-SHA256SUMS','atlas_rom720.qsf')}
  rows.update({'pll/atlas_text_pixel_pll.qip':b'dummy-test-only','map.exit-code':b'1\n'})
  def check(data):
   with tarfile.open(archive,'w:gz') as t:
    for name,value in data.items():
     info=tarfile.TarInfo(name);info.size=len(value);t.addfile(info,io.BytesIO(value))
   return review(archive,kit)
  assert check(rows)==dict(map_exit=1,fit_exit=None,sta_exit=None,physical_access_allowed=False,boot_qualified=False)
  for change in ({'SOURCE-SHA256SUMS':b'tamper'},{'atlas_rom720.qsf':b'tamper'},{'fit.exit-code':b'0'},{'../escape':b'bad'},
                 {'map.exit-code':b'0','fit.exit-code':b'0','sta.exit-code':b'0'}):
   try:check(dict(rows,**change))
   except (ValueError,KeyError):pass
   else:raise AssertionError(change)
  print('PASS ROM720 preliminary failure gate and five malformed input refusals')
if __name__=='__main__':main()
