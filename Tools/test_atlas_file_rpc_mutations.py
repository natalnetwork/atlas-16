"""Compiling executable file-RPC mutants, rejected by behavior tests."""
import os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
src=(ROOT/'Software/tools/atlas_file_rpc.c').read_text()
mutants=[
 ('crc-transfer','le32(p+560)!=crc32(p,560)','false','test_bad_frame_and_forged_ingress'),
 ('padding','!zero(p+48+q->bytes,512-q->bytes)','false','test_bad_frame_and_forged_ingress'),
 ('foreign-lease','&&g->lease==s->ingress.lease','','test_bad_frame_and_forged_ingress'),
 ('foreign-epoch','||q.epoch!=s->epoch','','test_bad_frame_and_forged_ingress'),
 ('offset-order','if(q->offset!=s->received)return FWR_BAD_OFFSET;','if(false)return FWR_BAD_OFFSET;','test_bad_name_offset_size_and_retry'),
 ('last-ack-bytes','!memcmp(s->data+s->last_offset,q->payload,q->bytes)','true','test_bad_name_offset_size_and_retry'),
 ('digest','if(CRYPTO_memcmp(s->digest,digest,32))','if(false)','test_digest_abort_expiry_clock_and_new_session'),
 ('terminal-receipt-lost','if(s->state==TERMINAL)return FWR_OK;','if(s->state==TERMINAL)return FWR_INCOMPLETE;','test_roundtrip_oracle_and_native_backend'),
 ('admission-receipt','if(!eq_receipt(&prior,&catalog.observed))','if(false)','test_independent_admission_and_completion_receipts'),
 ('completion-observation','if(observed.code==FWR_OK&&eq_receipt(&observed.receipt,&r.receipt))','if(true)','test_independent_admission_and_completion_receipts'),
 ('uncertain-release','else if(unknown(s))code=FWR_UNCERTAIN;','else if(false)code=FWR_UNCERTAIN;','test_uncertain_proposed_prior_other_and_revoke'),
 ('unknown-revoke','else if(unknown(s))s->revoked=true;','else if(false)s->revoked=true;','test_uncertain_proposed_prior_other_and_revoke'),
 ('deadline-edge','s->state==STAGING&&now>=s->deadline','s->state==STAGING&&now>s->deadline','test_trusted_catalog_clock_and_expire_boundaries'),
 ('confirmed-sector-diag','&&cname(r->affected,true)','&&true','test_bad_backend_and_fencing'),
 ('reconcile-identity','eq_receipt(&r.receipt,&s->proposed)?FWR_PROPOSED_VISIBLE:FWR_OTHER_GENERATION','FWR_PROPOSED_VISIBLE','test_uncertain_proposed_prior_other_and_revoke')]
with tempfile.TemporaryDirectory() as td:
    for label,old,new,test in mutants:
        assert src.count(old)==1,(label,src.count(old))
        p=Path(td)/f'{label}.c';p.write_text(src.replace(old,new,1))
        e=dict(os.environ,ATLAS_RPC_SOURCE=str(p))
        r=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_file_rpc.py'),'Test.'+test],env=e,text=True,capture_output=True,timeout=30)
        assert r.returncode!=0 and 'FAIL:' in r.stderr and 'Ran 1 test' in r.stderr,(label,r.stdout,r.stderr)
        print('REJECT executable mutant:',label)
print(f'PASS {len(mutants)} compiling behavioral mutants')
