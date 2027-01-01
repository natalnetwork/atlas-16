"""Exact R3 source deltas and local new Map gate; no actual R3 vendor result."""
import argparse,io,json,subprocess,sys,tarfile,tempfile,zipfile
from pathlib import Path
from package_atlas_document_v4_r3 import NAME,NAME_R2,NAME_R3,NEW_MODULE,REV,TOP
from review_atlas_document_v4_map import get_evidence
from review_atlas_document_v4_rebuild_fit import review,MAP

def main():
 p=argparse.ArgumentParser();p.add_argument('r2',type=Path);p.add_argument('combined_r2',type=Path);p.add_argument('r3',type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  with zipfile.ZipFile(a.r2) as z:base={n[len(NAME_R2)+1:]:z.read(n) for n in z.namelist()}
  with zipfile.ZipFile(a.r3) as z:z.extractall(d)
  root=d/NAME;source=root/'source-map-r3.zip'
  with zipfile.ZipFile(source) as z:candidate={n[len(NAME_R3)+1:]:z.read(n) for n in z.namelist()}
  changed={n for n in candidate if n not in base or candidate[n]!=base[n]}
  assert changed=={'SOURCE-SHA256SUMS',REV+'.qsf','START-HIER.txt','synth.sh','rtl/'+TOP+'.sv','rtl/atlas16_top.sv','rtl/'+NEW_MODULE,'map-review.json','collect_atlas_document_qts_bsp.py'},changed
  assert candidate[REV+'.qsf']==base[REV+'.qsf']+f'set_global_assignment -name SYSTEMVERILOG_FILE rtl/{NEW_MODULE}\n'.encode() and candidate[REV+'.sdc']==base[REV+'.sdc'] and candidate['QSYS-SHA256SUMS']==base['QSYS-SHA256SUMS']
  run=subprocess.run([sys.executable,str(root/'rebuild.py'),'extract',str(source),str(root)],capture_output=True,text=True);assert run.returncode==0,(run.stdout,run.stderr)
  with tarfile.open(a.combined_r2) as t:
   m=next(m for m in t if m.name.endswith('Map-R2-Evidence.tar.gz'));map2=d/'map2.tar.gz';map2.write_bytes(t.extractfile(m).read())
  rows=get_evidence(map2)
  # Synthetic vendor result only: exercise gate evaluation with exact new
  # manifests and original observed structural table as a fixture.
  for n in ('SOURCE-SHA256SUMS','QSYS-SHA256SUMS','map-review.json'):rows[n]=candidate[n]
  rows['post-source-check.log']=''.join(n+': OK\n' for _,n in (l.split('  ',1) for l in candidate['SOURCE-SHA256SUMS'].decode().splitlines())).encode()
  file=d/'synthetic-map.tar.gz'
  def archive(path,items):
   with tarfile.open(path,'w:gz') as t:
    for n,b in items.items():
     info=tarfile.TarInfo(n);info.size=len(b);t.addfile(info,io.BytesIO(b))
  archive(file,rows);gate=root/'gate.json';r=subprocess.run([sys.executable,str(root/'rebuild.py'),'gate',str(source),str(gate),'--archive',str(file)],capture_output=True,text=True);assert r.returncode==0,(r.stdout,r.stderr)
  g=json.loads(gate.read_text());assert g['map_kit_name']==NAME_R3 and g['fit_candidate'] and not g['physical_access_allowed']
  combined=d/'synthetic-combined.tar.gz';archive(combined,{'gate.log':b'fixture\n',NAME_R3+'/'+NAME_R3+'-Evidence.tar.gz':file.read_bytes()});assert review(combined,a.r3,NAME_R3)['map']['fit_candidate']
  rows['post-source-check.exit-code']=b'1\n';archive(file,rows);r=subprocess.run([sys.executable,str(root/'rebuild.py'),'gate',str(source),str(root/'bad.json'),'--archive',str(file)],capture_output=True,text=True);assert r.returncode!=0 and not (root/'bad.json').exists()
  print('PASS R3 exact delta whitelist, unchanged pins/SDC/Qsys, synthetic gate plus failed-drift refusal')
if __name__=='__main__':main()
