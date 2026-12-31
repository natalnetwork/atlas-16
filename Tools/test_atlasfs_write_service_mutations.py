"""Reject executable DOS2b authority, replay and failure-path mutants."""
import importlib.util,io,sys,types,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Software/tools'))
SRC=(ROOT/'Software/tools/atlasfs_write_service.py').read_text()
MUTANTS=[
 ('foreign grant','if g is not self._grant or g is None or self._revoked:', 'if g is None or self._revoked:','test_identity_forgery_and_deadline_policy'),
 ('unchecked offset','if offset!=pos:raise ServiceError("BAD_OFFSET")','if False:raise ServiceError("BAD_OFFSET")','test_invalid_requests_preserve_staging'),
 ('loose retransmit','if t.last==(offset,data):return pos','if t.last and t.last[0]==offset:return pos','test_invalid_requests_preserve_staging'),
 ('missing digest','if hashlib.sha256(blob).hexdigest()!=t.digest:','if False:','test_digest_mismatch_and_abort'),
 ('re-executed commit','if t.result is not None:return t.result\n            if len(t.data)!=t.length:', 'if len(t.data)!=t.length:','test_exact_commit_idempotence_and_pinned_mount'),
 ('uncertain release','if self._uncertain():raise ServiceError("UNCERTAIN")\n            self._clear()', 'self._clear()','test_uncertain_commit_is_not_retry'),
 ('stale receipt','if current.receipt!=receipt:raise ServiceError("STALE_GENERATION")','if False:raise ServiceError("STALE_GENERATION")','test_exact_commit_idempotence_and_pinned_mount'),
 ('idle deadline edge','self._time()>=t.deadline','self._time()>t.deadline','test_passive_status_and_expiry_poll'),
 ('implicit replacement','if name in self._files and not replace:raise ServiceError("EXISTS")','if False:raise ServiceError("EXISTS")','test_invalid_requests_preserve_staging'),
 ('unknown misreported','t.result=Reply(ident,t.name,"UNKNOWN","BACKEND_FAILURE")','t.result=Reply(ident,t.name,"UNCHANGED","BACKEND_FAILURE")','test_unexpected_post_rename_failure_fences'),
]
def main():
 for i,(name,old,new,test) in enumerate(MUTANTS):
    assert SRC.count(old)==1,(name,SRC.count(old))
    m=types.ModuleType('atlasfs_write_service');m.__file__='atlasfs_write_service.py';sys.modules[m.__name__]=m
    exec(compile(SRC.replace(old,new),m.__file__,'exec'),m.__dict__)
    spec=importlib.util.spec_from_file_location('mutant_fixture_'+str(i),ROOT/'Tools/test_atlasfs_write_service.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    out=io.StringIO();r=unittest.TextTestRunner(stream=out,verbosity=2).run(unittest.TestSuite([module.Test(test)]))
    assert r.testsRun==1 and not r.wasSuccessful(),name
    print('REJECT executable mutant:',name)
 print('PASS',len(MUTANTS),'DOS2b mutants rejected')
if __name__=='__main__':main()
