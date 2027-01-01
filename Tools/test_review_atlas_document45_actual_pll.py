#!/usr/bin/env python3
"""Regression against actual vendor's standalone assignment-only QIP.

The evidence remains local. No generated vendor files are committed.
"""
import argparse,tempfile
from pathlib import Path
from review_atlas_document_clock45_qsys import extract
from review_atlas_document_clock45_pll import inspect_dir
from package_atlas_document45_hid_fit import patch_qsf

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('evidence',type=Path)
 a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)/'evidence';extract(a.evidence,d)
  info=inspect_dir(d)
  assert info['explicit_hdl_relative_path']=='atlas_system_pll.v'
  assert set(info['referenced_file_sha256'])=={'atlas_system_pll.qip','atlas_system_pll.v'}
  assert info['system_pll_source_checked'] and not info['physical_access_allowed']
  qsf=b'set_global_assignment -name PROJECT_OUTPUT_DIRECTORY output_files_DOCUMENT_V4_MAP\nset_global_assignment -name SDC_FILE atlas_document_v4_map.sdc\nset_global_assignment -name QIP_FILE qsys/base.qip\nset_global_assignment -name NUM_PARALLEL_PROCESSORS 4\n'
  out=patch_qsf(qsf,set(),info['qip_relative_path'],info['explicit_hdl_relative_path']).decode()
  assert out.count('set_global_assignment -name VERILOG_FILE pll_system/atlas_system_pll.v\n')==1
  assert out.count('set_global_assignment -name QIP_FILE pll_system/atlas_system_pll.qip\n')==1
  qip=d/'atlas_system_pll.qip';v=d/'atlas_system_pll.v'
  mutations=[
   (v,b'45.000000 MHz',b'46.000000 MHz'),
   (v,b'.refclk\t(refclk)',b'.refclk\t(rst)'),
   (v,b'.outclk\t({outclk_0})',b'.outclk\t({locked})'),
   (v,b'module  atlas_system_pll(',b'module  other_pll('),
   (qip,b'PLL_AUTO_RESET OFF',b'PLL_AUTO_RESET ON'),
   (qip,b'PLL_BANDWIDTH_PRESET AUTO',b'PLL_BANDWIDTH_PRESET AUTO\nexec arbitrary'),
   (qip,b'PLL_AUTO_RESET OFF',b'PLL_AUTO_RESET OFF\n# unexpected bytes'),
  ]
  for f,old,new in mutations:
   orig=f.read_bytes();assert old in orig;f.write_bytes(orig.replace(old,new,1))
   try:
    try:inspect_dir(d)
    except ValueError:pass
    else:raise AssertionError('accepted changed standalone evidence '+repr(old))
   finally:f.write_bytes(orig)
  extra=d/'extra.v';extra.write_text('module extra; endmodule\n')
  try:inspect_dir(d)
  except ValueError:pass
  else:raise AssertionError('unbound additional HDL accepted')
  print('PASS exact actual assignment-only PLL QIP; explicit QSF HDL binding; eight mutations rejected')
if __name__=='__main__':main()
