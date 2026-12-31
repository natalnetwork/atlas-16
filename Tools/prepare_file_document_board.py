"""Opt-in document board source shell and Qsys source, not a fit/programming project."""
import argparse,hashlib,json,tempfile,shutil
from pathlib import Path
from prepare_file_admin_profile import render as prior,TOP as PRIOR_TOP,MODULE as PRIOR_MODULE
from prepare_file_document_qsys import derive as qsys,MODULE
from prepare_file_board_shell import replace_once,wire,bindings
from review_overlay_qsys_files import instances,one
from review_file_qsys import roles
TOP='atlas_file_document_board_top'
DRAINS={'adw_h_quiescent':'file_adw_h_quiescent','adw_c_quiescent_host':'file_adw_c_quiescent_host',
        'document_quiescent':'file_document_quiescent','document_code_fault':'file_document_code_fault'}
CORE={'FILE_DOC_CODE_PROTECTED':'file_document_code_policy','FILE_ADW_H_ACCESS':'file_management_access',
      'FILE_ADW_H_QUIESCENT':DRAINS['adw_h_quiescent'],'FILE_ADW_C_QUIESCENT_HOST':DRAINS['adw_c_quiescent_host'],
      'FILE_DOCUMENT_QUIESCENT':DRAINS['document_quiescent'],'FILE_DOC_CODE_FAULT':DRAINS['document_code_fault']}
ROLES={'address':'ADDR','read':'READ','write':'WRITE','byteenable':'BE','writedata':'WDATA','readdata':'RDATA','waitrequest':'WAIT'}
BUS={f'file_adw_{r}':f'file_adw_{r}' for r in (*roles(5),'reset')}
CORE.update({f'FILE_ADW_{port}':f'file_adw_{role}' for role,port in ROLES.items()})
def replace_instance_body(s,kind,instance,params,extra):
 name,old_params,old=one(instances(s,kind),kind)
 assert name==instance and not old_params and not set(old)&set(extra)
 marker=f'    {kind} {name}(\n'+bindings(old)+'\n    );'
 new=f'    {kind} #({params}) {name}(\n'+bindings({**old,**extra})+'\n    );'
 return replace_once(s,marker,new)
def render():
 s=prior()
 s=replace_once(s,'// SOURCE ONLY: typed AFSM provider. Protected HPS-only driver and generated review absent.','// SOURCE ONLY: document AFSM v2 provider. Protected HPS-only driver and generated review absent.')
 s=replace_once(s,'module '+PRIOR_TOP+' #(','module '+TOP+' #(')
 s=replace_once(s,PRIOR_MODULE+' hps_sys(',MODULE+' hps_sys(')
 fields=[wire('file_adw_'+r,w) for r,(_,w) in roles(5).items()]
 fields.extend(wire(n) for n in ('file_adw_reset','file_document_code_policy',*DRAINS.values()))
 s=replace_once(s,'    assign file_board_ready=','\n'.join(fields)+'\n    assign file_board_ready=')
 s=replace_once(s,'assign services_reset=!file_board_ready||file_admin_reset;','assign services_reset=!file_board_ready||file_admin_reset||file_adw_reset;')
 s=replace_instance_body(s,'atlas_file_supervisor_mmio','authority_provider','.DOCUMENT_PROFILE(1)',DRAINS)
 s=replace_instance_body(s,'atlas_file_board_services','file_services','.DOCUMENT_PROFILE(1)',{**DRAINS,'document_code_policy':'file_document_code_policy'})
 s=replace_once(s,'        .file_admin_reset(file_admin_reset)\n    );','        .file_admin_reset(file_admin_reset),\n'+bindings(BUS)+'\n    );')
 s=replace_once(s,'.FILE_SERVICE_CANDIDATE(1),','.FILE_SERVICE_CANDIDATE(1),.FILE_DOCUMENT_CANDIDATE(1),')
 s=replace_once(s,'        .FILE_AFGE_WAIT(file_afge_waitrequest)\n    );','        .FILE_AFGE_WAIT(file_afge_waitrequest),\n'+bindings(CORE)+'\n    );')
 return s
def derive(destination):
 dest=Path(destination).absolute()
 if dest.exists():raise FileExistsError(dest)
 dest.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='atlas-document-board-',dir=dest.parent) as tmp:
  out=Path(tmp)/'source';qsys(out)
  s=render();(out/(TOP+'.sv')).write_text(s)
  qmanifest=out/(MODULE+'_source.json');qmeta=json.loads(qmanifest.read_text());qmeta['board_shell_supplied']=True
  qmanifest.write_text(json.dumps(qmeta,indent=2,sort_keys=True)+'\n')
  manifest={'status':'document_board_source_only','top':TOP,'qsys':MODULE,
            'board_shell_sha256':hashlib.sha256(s.encode()).hexdigest(),
            'generated_review_complete':False,'protected_driver_supplied':False,
            'fit_allowed':False,'physical_access_allowed':False}
  (out/'board_source.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
  shutil.copytree(out,dest)
 print('PASS document board source only, no vendor generation, fit or hardware access')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('destination',type=Path);a=p.parse_args();derive(a.destination)
