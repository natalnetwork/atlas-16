"""Compiling fault/semantic mutants for durable epoch, adapter and C store."""
import os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 groups=[
 ('journal','ATLAS_JOURNAL_SOURCE','test_atlas_file_journal.py',[
 ('boot reuse','s.boot++;','if(!s.boot)s.boot=1;'),
 ('counter wrap','if(j->s.boot==UINT64_MAX)','if(false)'),
 ('serial wrap','if(j->s.serial==UINT64_MAX)','if(false)'),
 ('untrusted release','||drained!=1','||(drained!=1&&false)'),
 ('release wrong exact observation','if(!same(&j->s.observed,r))return AJ_MANUAL;','if(false)return AJ_MANUAL;'),
 ('overwrite existing proposal','return same(&j->s.proposed,r)?AJ_OK:AJ_STALE;','return AJ_OK;'),
 ('stale origin boot','g->boot!=j->s.boot||',''),
 ('skip stale temp cleanup','||!remove_stale_temp(j->dir)','||(false&&!remove_stale_temp(j->dir))'),
 ('ignore poisoned snapshot','if(j->poisoned)return AJ_FENCE;\n    *s=j->s;','if(false)return AJ_FENCE;\n    *s=j->s;'),
 ('accept pending release','if(j->s.phase!=AJ_RESOLVED||drained!=1)return AJ_FENCE;','if(drained!=1)return AJ_FENCE;'),
 ]),
 ('durable','ATLAS_DURABLE_SOURCE','test_atlas_file_durable.py',[
 ('core reuse same boot','if(atlas_journal_claim_service(j)!=AJ_OK)','if(false)'),
 ('reuse stale lease','||g->lease<=s->lease_high',''),
 ('skip begin before backing','if(atlas_journal_begin(s->journal,&s->ingress,prior,name,replace,len,digest,&serial)!=AJ_OK)return -1;','(void)atlas_journal_begin(s->journal,&s->ingress,prior,name,replace,len,digest,&serial);'),
 ('skip durable actual note','return atlas_journal_note(p->journal,p->serial,receipt);','(void)p;(void)receipt;return AJ_OK;'),
 ('accept unverified resolution','atlas_journal_reconcile(s->journal,serial,&actual,&classification)!=AJ_OK','(atlas_journal_reconcile(s->journal,serial,&actual,&classification)!=AJ_OK&&false)'),
 ('finish without drain','if(drained!=1){c=AJ_FENCE;goto done;}','if(false){c=AJ_FENCE;goto done;}'),
 ('finish unresolved','if(j.phase==AJ_PENDING){c=AJ_FENCE;goto done;}','if(false){c=AJ_FENCE;goto done;}'),
 ('ignore active bind','if(s->active)c=FWR_BUSY;','if(false)c=FWR_BUSY;'),
 ('no independent recovery','c=observe(s,r);if(c!=AJ_OK)return c;','*r=j.prior;'),
 ]),
 ('store','ATLAS_STORE_SOURCE','test_atlas_file_store.py',[
 ('blocked write ignored','if(t->s->blocked_write[i])','if(false)'),
 ('immutable mode ignored','(immutable&&(a.st_mode&0222))','(immutable&&false)'),
 ('digest mismatch ignored','||CRYPTO_memcmp(digest,r->digest,32)',''),
 ('directory unused bytes ignored','||!zero(b+SECTOR+(size_t)count*32,dir_bytes-(size_t)count*32)',''),
 ('reserved header ignored','||!zero(b+22,SECTOR-22)',''),
 ('invalid canonical name ignored','||!valid_name(e->name)',''),
 ('guest name empty/duplicate order','||(i&&strcmp(v->item[i-1].name,e->name)>=0)',''),
 ('proposal bypassed','if(propose(proposal_ctx,&proposed)!=AJ_OK)','if((void)proposal_ctx,false)'),
 ('unknown cutover treated unchanged','    t.attempted=true;','    t.attempted=false;'),
 ('exclusive lock ignored','if(flock(fd,(exclusive?LOCK_EX:LOCK_SH)|LOCK_NB))','if(flock(fd,(exclusive?LOCK_EX:LOCK_SH)|LOCK_NB)&&false)'),
 ])
 ]
 with tempfile.TemporaryDirectory() as td:
  for module,var,test,variants in groups:
   source=(ROOT/'Software/tools'/f'atlas_file_{module}.c').read_text()
   for i,(name,old,new) in enumerate(variants):
    assert source.count(old)==1,(name,source.count(old))
    p=Path(td)/f'{module}-{i}.c';p.write_text(source.replace(old,new,1))
    r=subprocess.run(['python',str(ROOT/'Tools'/test)],env=dict(os.environ,**{var:str(p)}),capture_output=True,text=True,timeout=90)
    assert r.returncode!=0 and 'FAIL:' in r.stderr and 'CalledProcessError' not in r.stderr,(module,name,r.stdout[-1800:],r.stderr[-1800:])
    print('PASS rejected',module,'mutant:',name,flush=True)
 print('PASS',sum(len(g[3]) for g in groups),'compiled mutants')
if __name__=='__main__':main()
