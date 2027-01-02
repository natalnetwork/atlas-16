"""Compiling deliberate weakenings of an independent SAVE confirmation."""
from pathlib import Path
import os,sys,subprocess,tempfile
ROOT=Path(__file__).resolve().parents[1]
ORIGINAL=(ROOT/'Software/tools/atlas_native_office_dialog_choice.c').read_text()
MUTANTS={
 'row-match':('return same(r,&a->selection)&&','return (void)r,'),
 'name-match':('&&!memcmp(a->name,name,17);','&&((void)name,true);'),
 'nonce-highwater':('&&a->nonce>c->last_confirm&&','&&'),
 'key-after-intent':('a->key_sequence>word(c->page,9)&&',''),
 'explicit-approval':('if(!x.approved){code=FWR_ABORTED;goto terminal;}','if(false){code=FWR_ABORTED;goto terminal;}'),
 'torn-confirmation':('a->approved==b->approved&&!memcmp(a->name,b->name,17);','!memcmp(a->name,b->name,17);'),
 'row-recheck':('||!same(&after,&a))goto fault;',')goto fault;'),
 'new-exclusive-target':('&&r->index==ATLAS_OFFICE_SAVE_NEW_TARGET',''),
 'new-replace':('new_file?0:1,out','1,out'),
 'new-padding':('else if(ended)return false;','else if(ended)continue;'),
 'pending-row-binding':('||(c->awaiting_confirm&&!same(&a,&c->held_result))',''),
}
# Keep parameters used in compiling mutants, not merely compile errors.
# Dropping highwater still needs c for the key check; dropping key
# still uses c for nonce. Each mutant must compile and reach assertion.
def main():
 with tempfile.TemporaryDirectory() as td:
    path=Path(td)/'choice.c'
    for name,(old,new) in MUTANTS.items():
        assert ORIGINAL.count(old)==1,(name,old)
        path.write_text(ORIGINAL.replace(old,new))
        r=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_office_save_confirmation.py')],env={**os.environ,'ATLAS_SAVE_CONFIRM_SOURCE':str(path)},capture_output=True,text=True,timeout=60)
        assert r.returncode!=0 and 'AssertionError' in r.stderr and 'CalledProcessError' not in r.stderr,(name,r.stdout,r.stderr)
        print('PASS mutant rejected',name,r.stderr.splitlines()[-1])
 print('PASS',len(MUTANTS),'compiling confirmation weakenings rejected')
if __name__=='__main__':main()
