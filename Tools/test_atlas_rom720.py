#!/usr/bin/env python3
"""Actual native ROM and isolated 720p board RTL, no physical access."""
import argparse,hashlib,subprocess,tempfile,zipfile
from pathlib import Path
from package_atlas_rom720 import package,NAME
ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/'Hardware'
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr')
 p.add_argument('--only',choices=('core','top'));a=p.parse_args()
 iv=a.iverilog_root.resolve();lib=iv/'lib/x86_64-linux-gnu/ivl'
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);kit=d/'candidate.zip';package(kit)
  with zipfile.ZipFile(kit) as z:
   root=NAME+'/';names=z.namelist()
   assert len(names)==len(set(names)) and all(n.startswith(root) and '..' not in Path(n).parts for n in names)
   z.extractall(d)
  project=d/NAME
  subprocess.run(['sha256sum','-c','SOURCE-SHA256SUMS'],cwd=project,check=True,capture_output=True)
  subprocess.run(['bash','-n','fit.sh'],cwd=project,check=True)
  assert len((project/'rom_test.hex').read_text().splitlines())==32768
  assert hashlib.sha256((project/'rom_test.hex').read_bytes()).hexdigest()=='682697a75bdade90c2e94ba88b533bed9a67377478404bc3f2be86cb50fc4109'
  files=sorted((project/'rtl').glob('*.sv'));assert len(files)==9
  for profile in ('core','top'):
   if a.only is not None and a.only!=profile:continue
   top='tb_atlas_rom720_'+profile;out=d/(top+'.vvp')
   sources=files+[HW/'rom720_selftest'/(top+'.sv')]
   if profile=='top':sources.append(HW/'sim/atlas_text_pixel_pll_fixture.sv')
   subprocess.run([iv/'bin/iverilog','-B',lib,'-g2012','-s',top,'-o',out,*sources],check=True,cwd=project)
   subprocess.run([iv/'bin/vvp','-M',lib,out],check=True,cwd=project,timeout=300)
if __name__=='__main__':main()
