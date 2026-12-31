"""Static and actual generated-input checks for v4 analysis-only kit."""
import argparse,hashlib,zipfile,tempfile,subprocess
from pathlib import Path
from package_atlas_document_v4_map import package,source_set,make_qsf,REV,NAME,TOP,MODULE
def main():
 p=argparse.ArgumentParser();p.add_argument('actual',type=Path);p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 paths=source_set(a.actual)
 for n in (TOP+'.sv','atlas_fpga_continuity_guard.sv','atlas_file_supervisor_mmio.sv','atlas_native_doc_hps_service.sv','atlas_file_board_services.sv','atlas_native_doc_witness_window.sv'):
  assert n in paths,n
 for n in ('atlas_file_admin_window.sv','atlas_file_hps_windows.sv','atlas_ne2000_cdc_mailbox.sv','atlas_overlay_register_cdc.sv','atlas_sha256_stream.sv'):
  assert n not in paths,n
 q=make_qsf(paths);assert f'TOP_LEVEL_ENTITY {TOP}' in q and f'QIP_FILE qsys/{MODULE}/synthesis/{MODULE}.qip' in q
 assert q.count('set_global_assignment -name SYSTEMVERILOG_FILE')==len(paths)
 assert 'set_global_assignment -name TOP_LEVEL_ENTITY atlas_hps_ddr_board_top' not in q
 with tempfile.TemporaryDirectory() as t:
  d=Path(t);zpath=d/'kit.zip';result=package(a.actual,zpath,a.iverilog_root)
  assert result['physical_access_allowed'] is False and result['map_only'] and not result['fit_allowed']
  with zipfile.ZipFile(zpath) as z:
   assert z.testzip() is None
   files={n.removeprefix(NAME+'/'):z.read(n) for n in z.namelist()}
   assert set(files)=={*('rtl/'+n for n in paths),REV+'.qpf',REV+'.qsf',REV+'.sdc','START-HIER.txt','synth.sh','copy_qsys.py','QSYS-SHA256SUMS','SOURCE-SHA256SUMS','collect_atlas_document_qts_bsp.py','map-review.json'}
   assert files['rtl/'+TOP+'.sv']==(a.actual/(TOP+'.sv')).read_bytes()
   assert 'quartus_map' in files['synth.sh'].decode() and not any(s in files['synth.sh'].decode() for s in ('quartus_pgm','quartus_asm','quartus_fit','quartus_sta'))
   expected={n:h for h,n in (ln.split('  ',1) for ln in files['SOURCE-SHA256SUMS'].decode().splitlines())}
   assert set(expected)==set(files)-{'SOURCE-SHA256SUMS'}
   assert all(hashlib.sha256(files[n]).hexdigest()==h for n,h in expected.items())
   assert not any(n.startswith('qsys/') for n in files)
  try:package(a.actual,zpath,a.iverilog_root)
  except (ValueError,OSError):pass
  else:raise AssertionError('overwrite allowed')
 print('PASS exact v4 source kit, no generated/vendor bytes or physical operation')
if __name__=='__main__':main()
