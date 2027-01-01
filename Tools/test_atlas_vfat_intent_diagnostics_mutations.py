"""Reject unsafe plain-language recovery result claims."""
import subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CASES={
 'summary-commit-claim':('Retained intent record readable; external outcome unknown, not a media identity match. Preserve evidence and do not retry.','Retained intent record proves media commit. You may reuse it.'),
 'summary-missing-permits-retry':('No internal intent found; not proof that no external write occurred. Do not retry.','No internal intent found; retry now.'),

 'automatic-retry':('Internal intent persistence is uncertain; preserve even a partial record and do not retry.','Internal intent persistence is uncertain; retry now.'),
 'claim-committed':('Only the target matches expected new content; this is not proof of transaction commit or physical durability.','Only the target matches expected new content; this proves transaction commit.'),
 'allow-impossible-success':('(r->exchange.code==AVX_OK&&(!r->intent_persisted||!r->replacement_started))','(r->exchange.code==AVX_OK&&(!r->intent_persisted||!r->replacement_started)&&0)'),
 'suppress-observation-failure':('r->exchange.code!=AVX_OK)return "No recovery conclusion','(r->exchange.code!=AVX_OK&&0))return "No recovery conclusion'),
}
def main():
 src=(ROOT/'Software/tools/atlas_vfat_intent_diagnostics.c').read_text()
 with tempfile.TemporaryDirectory() as td:
  for name,(before,after) in CASES.items():
   assert src.count(before)==1,(name,src.count(before));p=Path(td)/(name+'.c');p.write_text(src.replace(before,after,1))
   r=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_vfat_intent_descriptions.py'),'--source',str(p)],capture_output=True,text=True,timeout=60)
   assert r.returncode and 'AssertionError' in r.stderr and 'CalledProcessError' not in r.stderr,(name,r.stdout,r.stderr)
   print('REJECT',name)
 print('PASS',len(CASES),'unsafe diagnostic mutations rejected')
if __name__=='__main__':main()
