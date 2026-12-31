"""Separate opt-in lifetime diagnostic shell; never generates or fits hardware."""
import argparse,hashlib,json,shutil,tempfile
from pathlib import Path
from prepare_file_document_board import render as old_render,TOP as OLD,MODULE
from prepare_file_document_qsys import derive as qsys
from prepare_file_board_shell import replace_once,wire,bindings
TOP='atlas_file_document_lifetime_board_top'
SOURCES={
 'adw_h_nonce_fresh':'file_adw_h_nonce_fresh',
 'adw_c_nonce_fresh_host':'file_adw_c_nonce_fresh_host',
 'document_reset_fresh':'file_document_reset_fresh',
}
OUTPUTS={f'FILE_{k.upper()}':v for k,v in SOURCES.items()}
def render():
 s=old_render()
 s=replace_once(s,'// SOURCE ONLY: document AFSM v2 provider. Protected HPS-only driver and generated review absent.',
   '// SOURCE ONLY: document AFSM v3 lifetime diagnostics. No durable reset identity, protected driver or generated review.')
 s=replace_once(s,'module '+OLD+' #(','module '+TOP+' #(')
 s=replace_once(s,'    assign file_board_ready=','\n'.join(wire(n) for n in SOURCES.values())+'\n    assign file_board_ready=')
 s=replace_once(s,'atlas_file_supervisor_mmio #(.DOCUMENT_PROFILE(1)) authority_provider(',
   'atlas_file_supervisor_mmio #(.DOCUMENT_PROFILE(1),.DOCUMENT_LIFETIME(1)) authority_provider(')
 s=replace_once(s,'        .document_code_fault(file_document_code_fault)\n    );',
   '        .document_code_fault(file_document_code_fault),\n'+bindings(SOURCES)+'\n    );')
 s=replace_once(s,'        .FILE_ADW_WAIT(file_adw_waitrequest)\n    );',
   '        .FILE_ADW_WAIT(file_adw_waitrequest),\n'+bindings(OUTPUTS)+'\n    );')
 return s
def derive(destination):
 dest=Path(destination).absolute()
 if dest.exists():raise FileExistsError(dest)
 dest.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='atlas-document-lifetime-',dir=dest.parent) as tmp:
  out=Path(tmp)/'source';qsys(out)
  s=render();(out/(TOP+'.sv')).write_text(s)
  qmanifest=out/(MODULE+'_source.json');qmeta=json.loads(qmanifest.read_text());qmeta['board_shell_supplied']=True
  qmanifest.write_text(json.dumps(qmeta,indent=2,sort_keys=True)+'\n')
  manifest={'status':'document_lifetime_source_only','top':TOP,'qsys':MODULE,
            'board_shell_sha256':hashlib.sha256(s.encode()).hexdigest(),
            'generated_review_complete':False,'protected_driver_supplied':False,
            'fit_allowed':False,'physical_access_allowed':False}
  (out/'board_source.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
  shutil.copytree(out,dest)
 print('PASS document lifetime board source only; Qsys unchanged, no fit/programming or physical MMIO')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('destination',type=Path);a=p.parse_args();derive(a.destination)
