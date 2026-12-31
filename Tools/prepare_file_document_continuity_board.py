"""Distinct source-only AFSM v4 board shell; no fit or programming."""
import argparse,hashlib,json,shutil,tempfile
from pathlib import Path
from prepare_file_document_lifetime_board import render as old_render,TOP as OLD,MODULE
from prepare_file_document_qsys import derive as qsys
from prepare_file_board_shell import replace_once,wire,bindings
TOP='atlas_file_document_continuity_board_top'
OUTPUTS={'FILE_ACTUAL_SERVICE_RESET':'file_actual_service_reset','FILE_ACTUAL_CPU_RESET':'file_actual_cpu_reset'}
GUARD={'continuity_host_reset':'file_actual_service_reset||file_admin_reset||file_adw_reset',
       'continuity_cpu_reset':'file_actual_cpu_reset',
       'continuity_external_loss':'!KEY[0]||port_reset_active||!file_board_ready||overlay_host_protocol_fault',
       'continuity_bus_reset':'file_admin_reset'}

def render():
 s=old_render()
 s=replace_once(s,'// SOURCE ONLY: document AFSM v3 lifetime diagnostics. No durable reset identity, protected driver or generated review.',
   '// SOURCE ONLY: document AFSM v4 continuity candidate. No physical authorization, protected driver or fitted image.')
 s=replace_once(s,'module '+OLD+' #(','module '+TOP+' #(')
 s=replace_once(s,'    assign file_board_ready=','\n'.join(wire(n) for n in OUTPUTS.values())+'\n    assign file_board_ready=')
 s=replace_once(s,'atlas_file_supervisor_mmio #(.DOCUMENT_PROFILE(1),.DOCUMENT_LIFETIME(1)) authority_provider(',
   'atlas_file_supervisor_mmio #(.DOCUMENT_PROFILE(1),.DOCUMENT_LIFETIME(1),.DOCUMENT_CONTINUITY(1)) authority_provider(')
 s=replace_once(s,'        .document_reset_fresh(file_document_reset_fresh)\n    );',
   '        .document_reset_fresh(file_document_reset_fresh),\n'+bindings(GUARD)+'\n    );')
 s=replace_once(s,'        .FILE_DOCUMENT_RESET_FRESH(file_document_reset_fresh)\n    );',
   '        .FILE_DOCUMENT_RESET_FRESH(file_document_reset_fresh),\n'+bindings(OUTPUTS)+'\n    );')
 return s

def derive(destination):
 dest=Path(destination).absolute()
 if dest.exists():raise FileExistsError(dest)
 dest.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='atlas-document-continuity-',dir=dest.parent) as tmp:
  out=Path(tmp)/'source';qsys(out)
  s=render();(out/(TOP+'.sv')).write_text(s)
  qmanifest=out/(MODULE+'_source.json');qmeta=json.loads(qmanifest.read_text());qmeta['board_shell_supplied']=True
  qmanifest.write_text(json.dumps(qmeta,indent=2,sort_keys=True)+'\n')
  manifest={'status':'document_continuity_source_only','top':TOP,'qsys':MODULE,
            'board_shell_sha256':hashlib.sha256(s.encode()).hexdigest(),
            'generated_review_complete':False,'protected_driver_supplied':False,
            'fit_allowed':False,'physical_access_allowed':False}
  (out/'board_source.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
  shutil.copytree(out,dest)
 print('PASS document continuity board source only; Qsys unchanged, no fit/programming or physical MMIO')

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('destination',type=Path);a=p.parse_args();derive(a.destination)
