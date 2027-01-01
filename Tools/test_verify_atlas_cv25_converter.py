#!/usr/bin/env python3
"""Pinned official converter and private Python 2 runtime help smoke."""
import argparse,shutil,tempfile
from pathlib import Path
try:from verify_atlas_cv25_converter import verify_sources,verify_runtime_packages,smoke
except ImportError as e:raise AssertionError('missing pinned converter preflight') from e

def reject(fn):
 try:fn()
 except ValueError:return
 raise AssertionError('modified converter/runtime accepted')

def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('packages',type=Path);a=p.parse_args()
 r=smoke(a.source,a.packages);assert r['version']=='cv_bsp_generator.py 1.0' and r['python_version']=='Python 2.7.18' and len(r['sources'])==9 and len(r['runtime_packages'])==3 and not r['boot_qualified'] and not r['physical_access_allowed']
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);src=d/'src';shutil.copytree(a.source,src);(src/'hps.py').write_bytes(b'changed source');reject(lambda:verify_sources(src))
  shutil.rmtree(src);shutil.copytree(a.source,src);(src/'os.py').write_bytes(b'extra');reject(lambda:verify_sources(src))
  shutil.rmtree(src);shutil.copytree(a.source,src);(src/'hps.py').unlink();(src/'hps.py').symlink_to(a.source.resolve()/'hps.py');reject(lambda:verify_sources(src))
  pkg=d/'pkgs';pkg.mkdir();(pkg/'python2.7-minimal_2.7.18-8+deb11u1_amd64.deb').write_bytes(b'changed runtime package');reject(lambda:verify_runtime_packages(pkg))
 print('PASS pinned 9 source files, 3 runtime packages, actual converter help/version smoke, four refusals; no conversion or boot image')
if __name__=='__main__':main()
