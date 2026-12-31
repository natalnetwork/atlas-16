"""Synthetic Map report variants; not actual Quartus output."""
import argparse,io,tarfile,zipfile,tempfile,json
from pathlib import Path
from package_atlas_document_v4_map import NAME,REV,TOP
from review_atlas_document_v4_map import review,retention

def archive(p,rows):
 with tarfile.open(p,'w:gz') as t:
  for n,b in rows.items():
   i=tarfile.TarInfo('./'+n);i.size=len(b);t.addfile(i,io.BytesIO(b))
def main():
 p=argparse.ArgumentParser();p.add_argument('kit',type=Path);a=p.parse_args()
 with zipfile.ZipFile(a.kit) as z:
  rows={n:z.read(NAME+'/'+n) for n in ('SOURCE-SHA256SUMS','QSYS-SHA256SUMS','map-review.json')}
 for n,manifest in (('source','SOURCE-SHA256SUMS'),('qsys','QSYS-SHA256SUMS')):
  paths=[l.split('  ',1)[1] for l in rows[manifest].decode().splitlines()]
  rows['post-'+n+'-check.exit-code']=b'0\n';rows['post-'+n+'-check.log']=''.join(x+': OK\n' for x in paths).encode()
 rows['map.exit-code']=b'0\n';rows['map.log']=b'Info: Quartus Prime Analysis & Synthesis was successful. 0 errors, 3 warnings\n'
 rows[REV+'.map.summary']=f"""Analysis & Synthesis Status : Successful
Quartus Prime Version : 25.1std.0 Build 1129
Revision Name : {REV}
Top-level Entity Name : {TOP}
Family : Cyclone V
Logic utilization (in ALMs) : N/A until Partition Merge
Total registers : 123
Total block memory bits : 1,000
""".encode()
 rows[REV+'.map.rpt']=b'Analysis & Synthesis report\n'
 with tempfile.TemporaryDirectory() as td:
  x=Path(td)/'evidence.tar.gz'
  def good(data):archive(x,data);return review(x,a.kit)
  got=good(rows);assert got['map_success'] and not got['fit_candidate'] and not got['timing_passed'] and got['resource_estimates']['registers']==123
  fail=dict(rows);fail['map.exit-code']=b'1\n';fail['map.log']=b'Error (10170): synthetic\nError: Quartus Prime Analysis & Synthesis was unsuccessful. 1 error, 0 warnings\n'
  fail.pop(REV+'.map.summary');fail.pop(REV+'.map.rpt');assert not good(fail)['map_success']
  altered=dict(rows);altered['post-source-check.exit-code']=b'1\n';altered['post-source-check.log']=b'changed: FAILED\n'
  assert not good(altered)['map_success'] and not good(altered)['source_integrity_ok']
  for name,new in (('map.exit-code',b'1\n'),('map.log',rows['map.log']*2),('map.log',b'Error (10170): synthetic\n'+rows['map.log']),
   ('SOURCE-SHA256SUMS',b'bad'),('QSYS-SHA256SUMS',b'bad'),('map-review.json',b'{}'),
   ('post-qsys-check.log',b'fake: OK\n'),(REV+'.map.summary',rows[REV+'.map.summary'].replace(TOP.encode(),b'wrong')),
   (REV+'.map.summary',rows[REV+'.map.summary'].replace(b'25.1std',b'24.1std')),('extra.sof',b'not allowed'),('../outside',b'not allowed')):
   try:good(dict(rows,**{name:new}))
   except (ValueError,OSError,tarfile.TarError):pass
   else:raise AssertionError('unsafe actual Map evidence admitted: '+name)
  assert not good({k:v for k,v in rows.items() if k!=REV+'.map.summary'})['map_success']
 report="""Analysis & Synthesis report
; |atlas_instruction_overlay:instruction_overlay_candidate.store| ; 100 (50) ; 100 (50) ; 1,441,792 ; 0 ; 0 ;
; |hack_cpu:cpu_inst| ; 100 (50) ; 100 (50) ; 0 ; 0 ; 0 ;
; |atlas_overlay_register_bridge_v2:bridge| ; 100 (50) ; 100 (50) ; 0 ; 0 ; 0 ;
"""
 assert retention(report,'')['structural_retention_ok']
 for changed,log in ((report.replace('1,441,792','32'),''),
  (report.replace('|hack_cpu:cpu_inst| ; 100 (50) ; 100 (50)','|hack_cpu:cpu_inst| ; 100 (50) ; 0 (0)'),''),
  (report,'Critical Warning (18061): ignored\n    Critical Warning (18010): power up high')):
  assert not retention(changed,log)['structural_retention_ok']
 print('PASS 11 malformed Map evidence variants rejected; 3 structural retention failures blocked')

if __name__=='__main__':main()
