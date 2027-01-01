"""Synthetic targeted timing evidence: report arrival never implies physical signoff."""
import json,tempfile,zipfile
from pathlib import Path
from review_atlas_document_v4_timing import review,REPORTS,NAME,CHECK
from test_review_atlas_afsm_fit_evidence import make_tar

def main():
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);kit=d/'kit.zip';tar=d/'e.tar.gz';gate=json.dumps({'fit_success':True,'timing_reports_available':True,'fit_candidate':True,'physical_access_allowed':False}).encode()
  with zipfile.ZipFile(kit,'x') as z:z.writestr(NAME+'/map-gate.json',gate)
  log=''.join(f'ATLAS16 CORNER {m} 1100mV {t}C\n' for m in ('slow','fast') for t in (-40,100))+'ATLAS16 TARGETED REPORTS DONE; errors=0\n'
  status='report\tstatus\nguard_registers\t1\ncontinuity_marker_registers\t1\n'+''.join(n+'\tOK\n' for n in sorted(REPORTS))
  path=b'; Slack ; From Node ; To Node ; Launch Clock ; Latch Clock ;\n; -0.5 ; A ; continuity_ok ; sys_clk ; sys_clk ;\n'
  rows={'map-gate.json':gate,'timing.exit-code':b'0\n','timing.log':log.encode(),'postcheck.log':CHECK,'postcheck.exit-code':b'0\n','report_status.tsv':status.encode(),'register_inventory.tsv':b'register\ttype\natlas_fpga_continuity_guard:guard|continuity_ok\treg\n'}
  rows.update({n+'.rpt':path if n.startswith(('sys_setup','sys_hold','guard_')) else b'fixture\n' for n in REPORTS})
  def evaluate(r):make_tar(tar,r);return review(tar,kit)
  got=evaluate(rows);assert got['reports_complete'] and got['integrity_ok'] and got['paths']['guard_recovery_slow_cold']['negative_count']==1 and not got['physical_access_allowed'] and not got['raw_async_loss_width_qualified']
  changed=dict(rows,**{'guard_recovery_slow_cold.rpt':b'No paths.\n'});got=evaluate(changed);assert not got['paths']['guard_recovery_slow_cold']['path_data_available'] and not got['raw_async_loss_width_qualified']
  changed=dict(rows,**{'timing.exit-code':b'1\n','report_status.tsv':status.replace('guard_removal_fast_hot\tOK','guard_removal_fast_hot\tERROR').encode()});changed.pop('guard_removal_fast_hot.rpt');got=evaluate(changed);assert not got['reports_complete'] and 'guard_removal_fast_hot' in got['failed_reports']
  got=evaluate(dict(rows,**{'postcheck.exit-code':b'1\n','postcheck.log':b'mutated\n'}));assert not got['integrity_ok'] and not got['reports_complete']
  for k,b in (('map-gate.json',b'wrong'),('postcheck.log',b'wrong'),('report_status.tsv',status.replace('guard_registers\t1','guard_registers\t0').encode()),('timing.log',b'no completion'),('../escape',b'x'),('guard_hold_slow_hot.rpt',b'; Slack ; From Node ; To Node ; Launch Clock ; Latch Clock ;\n; NaN ; A ; B ; C ; D ;\n')):
   try:evaluate(dict(rows,**{k:b}))
   except ValueError:pass
   else:raise AssertionError(k)
  print('PASS 4 targeted timing evidence scenarios and 6 malformed refusals')
if __name__=='__main__':main()
