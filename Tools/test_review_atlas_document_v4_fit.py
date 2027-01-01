"""Synthetic Fitter status/timing reports with actual R2 Map gate. No hardware."""
import argparse,json,tempfile,zipfile
from pathlib import Path
from audit_hps_ddr_fit import CORNERS,CHECKS
from package_atlas_document_v4_fit import NAME
from package_atlas_document_v4_map import REV,TOP
from review_atlas_document_v4_map import get_evidence
from review_atlas_afsm_fit_evidence import expected_pins
from test_review_atlas_afsm_fit_evidence import make_tar

def main():
 p=argparse.ArgumentParser();p.add_argument('map_archive',type=Path);p.add_argument('kit',type=Path);p.add_argument('--rebuild-kit',type=Path);a=p.parse_args()
 try:from review_atlas_document_v4_fit import review
 except ImportError:raise AssertionError('document v4 fit reviewer missing') from None
 with zipfile.ZipFile(a.kit) as z:gate=z.read(NAME+'/map-gate.json')
 actual=get_evidence(a.map_archive)
 rows={n:actual[n] for n in ('SOURCE-SHA256SUMS','QSYS-SHA256SUMS',REV+'.map.summary',REV+'.map.rpt')}
 check=b'PASS: verified matching Map evidence and all source/Qsys hashes\n'
 pins=''.join(f'{n} : {ball} : {direction} : {io_std} : extra\n' for n,(ball,direction,io_std) in expected_pins().items()).encode()
 timing=''.join(f"Type : {c} Model {k} '{clock}'\nSlack : 0.123\nTNS : 0.000\n" for c in CORNERS for k,clocks in (("Setup",("sys_clk","clk_25","hdmi_fwd")),("Hold",("sys_clk","clk_25","hdmi_fwd")),("Recovery",("sys_clk","clk_25")),("Removal",("sys_clk","clk_25")),("Minimum Pulse Width",("sys_clk","clk_25"))) for clock in clocks).encode()
 sta=b'; sys_clk ; Base ; 20.000 ; 50.000 MHz ;\n; clk_25 ; Generated ; 40.000 ; 25.000 MHz ;\n; hdmi_fwd ; Generated ; 40.000 ; 25.000 MHz ;\n'
 summary=f'Fitter Status : Successful - fixture\nQuartus Prime Version : 25.1std.0 fixture\nRevision Name : {REV}\nTop-level Entity Name : {TOP}\nFamily : Cyclone V\nDevice : 5CSEBA6U23I7\nTiming Models : Final\nLogic utilization (in ALMs) : 14,500 / 41,910 ( 35 % )\nTotal registers : 22112\nTotal pins : 172 / 288 ( 60 % )\nTotal block memory bits : 1,924,128 / 5,703,680 ( 34 % )\nTotal DSP Blocks : 2 / 112 ( 2 % )\n'
 rows.update({'map-gate.json':gate,'fit.log':b'Info: Quartus Prime Fitter was successful. 0 errors, 3 warnings\n','fit.exit-code':b'0\n','sta.log':b'Info: Quartus Prime Timing Analyzer was successful. 0 errors, 1 warning\n','sta.exit-code':b'0\n','fit-precheck.log':check,'fit-postcheck.log':check,'fit-postcheck.exit-code':b'0\n','sta-postcheck.log':check,'sta-postcheck.exit-code':b'0\n',REV+'.fit.summary':summary.encode(),REV+'.fit.rpt':b'Fitter report fixture\n',REV+'.sta.summary':timing,REV+'.sta.rpt':sta,REV+'.pin':pins})
 with tempfile.TemporaryDirectory() as td:
  tar=Path(td)/'fit.tar.gz'
  def evaluate(r):make_tar(tar,r);return review(tar,a.kit)
  r=evaluate(rows);assert r['fit_success'] and r['reported_timing_nonnegative'] and r['pin_matches']==172 and r['integrity_ok'] and not r['physical_access_allowed']
  if a.rebuild_kit:
   from review_atlas_document_v4_rebuild_fit import MAP,FIT
   from package_atlas_document_v4_timing import package as timing_package,NAME as TIMING_NAME
   combined=Path(td)/'combined.tar.gz';out=Path(td)/'timing.zip'
   make_tar(combined,{'gate.log':b'PASS\n',MAP:a.map_archive.read_bytes(),FIT:tar.read_bytes()})
   timing_package(combined,a.rebuild_kit,out)
   with zipfile.ZipFile(out) as z:
    gate=json.loads(z.read(TIMING_NAME+'/map-gate.json'))
    assert gate['fit_success'] and not gate['physical_access_allowed'] and gate['reviewed_setup_slack_ns']==0.123
    assert 'report_min_pulse_width' in z.read(TIMING_NAME+'/paths.tcl').decode()
    assert 'set_false_path' not in z.read(TIMING_NAME+'/paths.tcl').decode()
    assert 'quartus_fit' not in z.read(TIMING_NAME+'/timing.sh').decode()
   print('PASS targeted timing kit built from exact synthetic FIT gate')
  bad=dict(rows,**{REV+'.sta.summary':timing.replace(b'Slack : 0.123',b'Slack : -0.123',1)});r=evaluate(bad);assert r['fit_success'] and not r['reported_timing_nonnegative']
  altered=dict(rows,**{'fit-postcheck.exit-code':b'1\n','fit-postcheck.log':b'source changed\n','sta.exit-code':b'not-run\n','sta-postcheck.exit-code':b'not-run\n','sta-postcheck.log':b'Not run.\n','sta.log':b'TimeQuest not run because Fitter or integrity check failed.\n'})
  for n in list(altered):
   if n.startswith(REV+'.sta.'):altered.pop(n)
  r=evaluate(altered);assert not r['integrity_ok'] and not r['fit_candidate'] and not r['physical_access_allowed']
  after=dict(rows,**{'sta-postcheck.exit-code':b'1\n','sta-postcheck.log':b'source changed\n'});r=evaluate(after);assert not r['integrity_ok'] and not r['fit_candidate']
  for k,v in (('SOURCE-SHA256SUMS',b'changed'),(REV+'.map.rpt',b'wrong'),('fit-precheck.log',b'wrong'),('fit-postcheck.log',b'wrong'),('sta-postcheck.log',b'wrong'),('fit.log',b'wrong'),('map-gate.json',b'{}'),('bitstream.sof',b'never')):
   try:evaluate(dict(rows,**{k:v}))
   except ValueError:pass
   else:raise AssertionError('accepted '+k)
  print('PASS document v4 Fit/STA report gate: 4 scenarios and 8 malformed refusals')
if __name__=='__main__':main()
