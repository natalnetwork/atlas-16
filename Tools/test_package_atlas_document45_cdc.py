#!/usr/bin/env python3
"""Synthetic package tests, including local exact source/report gate."""
import json,subprocess,sys,tempfile,zipfile
from pathlib import Path
from test_review_atlas_document45_hid_fit import fixture,report,SYS,PIX
from test_review_atlas_afsm_fit_evidence import make_tar
from review_atlas_document45_hid_fit import NAME as FIT,REV
from package_atlas_document45_cdc import package,NAME

def main():
 with tempfile.TemporaryDirectory() as td:
  root=Path(td);kit=root/'fit.zip';ev=root/'fit.tar.gz';good=fixture(kit)
  project=root/FIT
  with zipfile.ZipFile(kit) as z:z.extractall(root)
  for n,b in good.items():
   p=project/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  make_tar(ev,good);out=root/'cdc.zip';package(ev,kit,out)
  with zipfile.ZipFile(out) as z:z.extractall(root)
  c=root/NAME;g=json.loads((c/'gate.json').read_text())
  assert g['system_clock']==SYS and g['pixel_clock']==PIX and g['fit_candidate'] and not g['physical_access_allowed']
  def run():
   return subprocess.run([sys.executable,str(c/'verify_local.py'),str(project)],capture_output=True)
  assert run().returncode==0
  # Exact source and report binding, including QSF metadata tolerance only
  # if the actual original Fit archive reported those bytes.
  for n in (REV+'.qsf','rtl/'+g['top']+'.sv','SOURCE-SHA256SUMS',report('sta.rpt'),'fit.log'):
   p=project/n;old=p.read_bytes();p.write_bytes(old+b'\nchanged');assert run().returncode!=0,n;p.write_bytes(old)
  assert run().returncode==0
  subprocess.run(['bash','-n',str(c/'cdc.sh')],check=True)
  t=(c/'cdc.tcl').read_text();assert 'project_open -revision '+REV+' '+REV in t
  assert 'report_metastability' in t and 'report_ucp' in t and 'report_clock_transfers' in t and 'report_min_pulse_width' in t
  # Exercise the actual generated Tcl orchestration, not the vendor engine.
  from test_atlas_document_v4_timing_paths import SCRIPT
  stub=SCRIPT.replace('set quartus(args) [list [lindex $argv 0]]',
      'set quartus(args) [list [lindex $argv 0] {system_pll|PLL_OUTPUT_COUNTER|divclk} {native_pixel|PLL_OUTPUT_COUNTER|divclk}]')
  stub=stub.replace('proc get_registers args', '''proc get_clocks {pattern} {global fault;set s {system_pll|PLL_OUTPUT_COUNTER|divclk};set p {native_pixel|PLL_OUTPUT_COUNTER|divclk};if {$fault==2} {return [list $s $s $p]};return [list $s $p other]}
proc get_collection_size {args} {llength [lindex $args 0]}
proc get_clock_info {option clock} {return $clock}
proc get_registers args''').replace('*guard_recovery_slow_cold*','*sys_recovery_slow_cold*')
  f=root/'tcl-fixture.tcl';f.write_text(stub)
  for fault in (0,1,2):
   dest=root/('tcl-'+str(fault));dest.mkdir()
   r=subprocess.run(['tclsh',str(f),str(dest),str(fault),str(c/'cdc.tcl')],capture_output=True,text=True)
   assert bool(r.returncode)==bool(fault),(r.stdout,r.stderr)
   if fault==2:
    assert not (dest/'report_status.tsv').exists();continue
   stat=(dest/'report_status.tsv').read_text()
   assert stat.count('\tOK')==43-fault and stat.count('\tERROR')==fault,stat
   assert (dest/'pix_removal_fast_hot.rpt').is_file()
   assert 'ATLAS16 DOCUMENT45 CDC REPORTS DONE; errors='+str(fault) in r.stdout
  # Diagnose negative timing only if exact structural/clock/pin checks pass.
  neg=dict(good);neg[report('sta.summary')]=neg[report('sta.summary')].replace(b'Slack : 0.123',b'Slack : -0.123',1)
  make_tar(ev,neg);package(ev,kit,root/'negative.zip')
  with zipfile.ZipFile(root/'negative.zip') as z:assert not json.loads(z.read(NAME+'/gate.json'))['fit_candidate']
  # Actual Fit-added version metadata is accepted only as the observed bytes.
  q=REV+'.qsf';appended=good[q]+b'\nset_global_assignment -name LAST_QUARTUS_VERSION "25.1std.0 Lite Edition"\n'
  make_tar(ev,dict(good,**{q:appended}));meta=root/'meta.zip';package(ev,kit,meta)
  dest=root/'meta';dest.mkdir()
  with zipfile.ZipFile(meta) as z:z.extractall(dest)
  v=dest/NAME/'verify_local.py'
  assert subprocess.run([sys.executable,str(v),str(project)],capture_output=True).returncode!=0
  (project/q).write_bytes(appended)
  assert subprocess.run([sys.executable,str(v),str(project)],capture_output=True).returncode==0
  (project/q).write_bytes(good[q])
  for i,(n,b) in enumerate(((report('sta.rpt'),good[report('sta.rpt')].replace(b'22.222',b'20.000')),('final-source.exit-code',b'1\n'),(REV+'.qsf',b'wrong'),('fit.log',b'no completion'))):
   bad=dict(good,**{n:b});make_tar(ev,bad)
   try:package(ev,kit,root/f'bad{i}.zip')
   except ValueError:pass
   else:raise AssertionError('wrong project/report accepted '+n)
  print('PASS source/report-pinned CDC kit, four rejection scenarios, five local mutations and negative-path diagnostic')
if __name__=='__main__':main()
