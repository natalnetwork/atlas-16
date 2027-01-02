"""Compiling mutation checks against actual authority and fault paths."""
import os,subprocess,tempfile,sys
from pathlib import Path
from test_atx3_native_event import ROOT
def main():
    src=ROOT/'Software/tools/atlas_app_state_capture.c';source=src.read_text()
    scope='test_atlas_app_state_capture.py';fault='test_atlas_app_state_capture_faults.py'
    cases=[
        ('skip upfront current-scope check','out.code=atlas_doc_capture_check_live(s,g,r);',
         'out.code=FWR_OK;',scope),
        ('malformed typed data reported as success','else out.code=FWR_INVALID_REQUEST;',
         'else out.code=FWR_OK;',scope),
        ('retain unsealed ticket after append failure','if(atlas_doc_capture_release(s,g,r,ticket)!=FWR_OK)atlas_doc_capture_revoke(s);',
         '(void)ticket;',fault),
        ('codec hash failure not sticky','out.code=FWR_HASH_FAULT;atlas_doc_capture_revoke(s);',
         'out.code=FWR_HASH_FAULT;',fault)
    ]
    with tempfile.TemporaryDirectory() as td:
        for i,(name,old,new,test) in enumerate(cases):
            assert source.count(old)==1,name
            p=Path(td)/f'mut{i}.c';p.write_text(source.replace(old,new))
            env={**os.environ,'ATLAS_APP_STATE_CAPTURE_SOURCE':str(p)}
            r=subprocess.run([sys.executable,str(ROOT/'Tools'/test)],env=env,capture_output=True,text=True,timeout=120)
            output=r.stdout+r.stderr
            assert r.returncode!=0 and ('AssertionError' in output or 'Assertion ' in output), (name,output)
            print('PASS compiling mutation rejected:',name)
if __name__=='__main__':main()
