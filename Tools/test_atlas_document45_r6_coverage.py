#!/usr/bin/env python3
"""R6 detail coverage metadata integrity and exact group inventory."""
from pathlib import Path
import hashlib,json,subprocess,tempfile
from package_atlas_document45_r5_coverage import tcl as r5_tcl
try:
 from package_atlas_document45_r6_coverage import tcl,VERIFY,canonical_qsf_hashes
except ImportError:
 raise SystemExit('R6 bounded metadata verifier not implemented')
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 assert '[llength $atlas_d45_cuts]!=30' in tcl()
 assert '[llength $atlas_d45_bundles]!=9' in tcl()
 assert tcl().replace('[llength $atlas_d45_cuts]!=30','[llength $atlas_d45_cuts]!=28')==r5_tcl()
 with tempfile.TemporaryDirectory() as tmp:
  d=Path(tmp);p=d/'project';p.mkdir()
  q=b'set_global_assignment -name FAMILY "Cyclone V"\n'
  meta=b'\nset_global_assignment -name LAST_QUARTUS_VERSION "25.1std.0 Lite Edition"'
  (d/'verify_local.py').write_text(VERIFY)
  (d/'gate.json').write_text(json.dumps(dict(files={'atlas_document45_hid.qsf':sha(q),'x.sv':sha(b'abc')},qsf_accepted_sha256=canonical_qsf_hashes(q))))
  (p/'x.sv').write_bytes(b'abc')
  def run(value,expected):
   (p/'atlas_document45_hid.qsf').write_bytes(value)
   r=subprocess.run(['python3',str(d/'verify_local.py'),str(p)],capture_output=True)
   assert (r.returncode==0)==expected,(value,r.stdout,r.stderr)
  for x in (q,q+meta,q+meta+b'\n'):run(x,True)
  for x in (q+meta+b'\n'+meta,q+b'\nset_global_assignment -name FAMILY "Other"',q+meta+b'\n#comment',q+meta.replace(b'25.1',b'25.2')):run(x,False)
  (p/'x.sv').write_bytes(b'changed');run(q,False)
 from test_atlas_document45_r5_coverage import main as coverage_stub
 coverage_stub(tcl,30)
 print('PASS R6 exact canonical QSF variants and five rejected mutations; 30/9 coverage groups')
if __name__=='__main__':main()
