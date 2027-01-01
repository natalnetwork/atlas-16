#!/usr/bin/env python3
"""Synthetic post-fit report reviewer tests, no vendor result claim."""
import json,tempfile,zipfile
from pathlib import Path
from test_review_atlas_document45_hid_fit import fixture
from test_review_atlas_afsm_fit_evidence import make_tar
from package_atlas_document45_cdc import package,NAME
from review_atlas_document45_cdc import review,REPORTS,CORNERS

def main():
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);fit=d/'f.zip';fe=d/'f.tar.gz';kit=d/'c.zip';archive=d/'c.tar.gz'
  make_tar(fe,fixture(fit));package(fe,fit,kit)
  with zipfile.ZipFile(kit) as z:g=z.read(NAME+'/gate.json')
  gate=json.loads(g);names=['core|clock_sync[0]','core|clock_sync[1]']
  rows={'gate.json':g,'cdc.exit-code':b'0\n','postcheck.exit-code':b'0\n',
        'postcheck.log':f"PASS exact reviewed sources and Fit evidence {len(gate['files'])}\n".encode(),
        'report_status.tsv':('report\tstatus\n'+''.join(n+'\tOK\n' for n in sorted(REPORTS))).encode(),
        'register_inventory.tsv':('register\ttype\n'+''.join(n+'\tFF\n' for n in names)).encode(),
        'cdc.log':('ATLAS16 REGISTER INVENTORY 2\n'+''.join('ATLAS16 CORNER '+m+' 1100mV '+str(t)+'C\n' for m,t,_ in CORNERS)
                   +'ATLAS16 DOCUMENT45 CDC REPORTS DONE; errors=0\nInfo: Quartus Prime Timing Analyzer was successful. 0 errors, 1 warning\n').encode()}
  for s in REPORTS:
   rows[s+'.rpt']=b'No paths to report.\n'
  rows['unconstrained.rpt']=b'; Unconstrained Clocks ; 0 ; 0 ;\n'
  rows['clock_setup.rpt']=b'Setup Transfers\n';rows['clock_hold.rpt']=b'Hold Transfers\n'
  for _,_,c in CORNERS:rows['mtbf_'+c+'.rpt']=b'Number of Synchronizer Chains Found: 0\nThe design MTBF is not calculated\n'
  def run(r):
   make_tar(archive,r);return review(fe,fit,archive,kit)
  x=run(rows);assert x['reports_complete'] and not x['physical_access_allowed'] and not x['timing_exception_allowed'] and not x['boot_qualified']
  for n,b in (('gate.json',b'{}'),('report_status.tsv',rows['report_status.tsv']+b'unconstrained\tOK\n'),
              ('cdc.log',rows['cdc.log'].replace(b'errors=0',b'errors=1')),('register_inventory.tsv',rows['register_inventory.tsv']+b'core|clock_sync[0]\tFF\n'),
              ('clock_setup.rpt',b'no table\n'),('unconstrained.rpt',b'; Unconstrained Clocks ; 1 ; 0 ;\n'),
              ('mtbf_slow_hot.rpt',b'Number of Synchronizer Chains Found: 2\n'),('extra.sof',b'not allowed')):
   try:run(dict(rows,**{n:b}))
   except ValueError:pass
   else:raise AssertionError('accepted corrupt report '+n)
  for n in ('pulse_slow_hot.rpt','register_inventory.tsv'):
   bad=dict(rows);bad.pop(n)
   try:run(bad)
   except ValueError:pass
   else:raise AssertionError('accepted missing '+n)
  bad=dict(rows,**{'postcheck.exit-code':b'1\n','postcheck.log':b'source/report changed\n'})
  assert not run(bad)['reports_complete']
  print('PASS synthetic exact CDC evidence, ten rejected mutations, fail-closed local postcheck; no board qualification')
if __name__=='__main__':main()
