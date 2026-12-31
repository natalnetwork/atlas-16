"""New AFSM v3 shell: no changes in Qsys or physical pins. Synthetic elaboration."""
import argparse,hashlib,json,re,tempfile
from pathlib import Path
from prepare_file_document_board import derive as old_derive,render as old_render,TOP as OLD,MODULE
from prepare_file_board_shell import wire
from review_overlay_qsys_files import instances,one
from test_prepare_file_document_board import elaborate,declarations,require
TOP='atlas_file_document_lifetime_board_top'
SOURCES={
 'adw_h_nonce_fresh':'file_adw_h_nonce_fresh',
 'adw_c_nonce_fresh_host':'file_adw_c_nonce_fresh_host',
 'document_reset_fresh':'file_document_reset_fresh',
}
OUTPUTS={f'FILE_{k.upper()}':v for k,v in SOURCES.items()}
def review(old,new):
 require(declarations(new,TOP)==declarations(old,OLD),'physical pins changed')
 for kind in ('atlas16_top','atlas_file_board_services','atlas_file_supervisor_mmio',MODULE):
  a=one(instances(old,kind),'old '+kind);b=one(instances(new,kind),'new '+kind)
  params={**a[1],'DOCUMENT_LIFETIME':'1'} if kind=='atlas_file_supervisor_mmio' else a[1]
  extra=OUTPUTS if kind=='atlas16_top' else SOURCES if kind=='atlas_file_supervisor_mmio' else {}
  require(a[0]==b[0] and b[1]==params and b[2]=={**a[2],**extra},kind+' binding mismatch')
 for v in SOURCES.values():
  require(new.count(wire(v))==1,'freshness wire mismatch')
  require(len(re.findall(r'(?<!\.)\b'+v+r'\b',new))==3,'freshness net has unauthorized driver or consumer')
 return one(instances(new,MODULE),'Qsys')[2]
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--red',action='store_true');a=p.parse_args()
 if a.red:
  review(old_render(),old_render())
  return
 from prepare_file_document_lifetime_board import derive,render
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);prior=d/'prior';dest=d/'current';old_derive(prior);derive(dest)
  src=(dest/(TOP+'.sv')).read_text();require(src==render(),'nondeterministic source')
  old=(prior/(OLD+'.sv')).read_text();bind=review(old,src)
  qrel=MODULE+'.qsys';require((dest/qrel).read_bytes()==(prior/qrel).read_bytes(),'Qsys modified')
  ip=lambda p:{x.relative_to(p):x.read_bytes() for x in (p/'ip').rglob('*') if x.is_file()}
  require(ip(dest)==ip(prior),'IP source changed')
  manifest=json.loads((dest/'board_source.json').read_text())
  require(manifest['board_shell_sha256']==hashlib.sha256(src.encode()).hexdigest(),'shell hash')
  require(not any(manifest[k] for k in ('generated_review_complete','protected_driver_supplied','fit_allowed','physical_access_allowed')),'authority claimed')
  cases=[('.DOCUMENT_LIFETIME(1)','.DOCUMENT_LIFETIME(0)'),
         ('.FILE_ADW_H_NONCE_FRESH(file_adw_h_nonce_fresh)',".FILE_ADW_H_NONCE_FRESH()"),
         ('.adw_c_nonce_fresh_host(file_adw_c_nonce_fresh_host)',".adw_c_nonce_fresh_host(file_adw_h_nonce_fresh)"),
         ('.document_reset_fresh(file_document_reset_fresh)',".document_reset_fresh(1'b1)"),
         ('wire file_document_reset_fresh;','wire [1:0] file_document_reset_fresh;'),
         ('wire file_adw_h_nonce_fresh;','wire file_adw_h_nonce_fresh;\nassign file_adw_h_nonce_fresh=1;')]
  for i,(before,after) in enumerate(cases):
   require(before in src,'mutation anchor')
   try:review(old,src.replace(before,after,1))
   except (ValueError,AssertionError):pass
   else:raise AssertionError(f'accepted mutation {i}')
  elaborate(a.iverilog_root.resolve(),dest/(TOP+'.sv'),TOP,bind,d)
  try:derive(dest)
  except FileExistsError:pass
  else:raise AssertionError('overwrites existing output')
  print(f'PASS AFSM v3 source-only shell; {len(cases)} binding defects rejected; Qsys and pins unchanged')
if __name__=='__main__':main()
