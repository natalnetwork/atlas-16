"""Compiling negative mutations of exact source receipt and import handoff."""
import subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
cases=[
    ("store","unguarded-source","    if(!s->guard)return fail(&t,FWR_ACCESS,EACCES,UINT32_MAX,0);","    /* remove guarded-source requirement */"),
    ("store","stale-receipt","if(!same(prior,&snap.r)){fail(&t,FWR_STALE_GENERATION,0,UINT32_MAX,0);goto done;}","if(prior->generation==UINT64_MAX){fail(&t,FWR_STALE_GENERATION,0,UINT32_MAX,0);goto done;}"),
    ("store","no-full-receipt","if(!same(prior,&snap.r)){fail(&t,FWR_STALE_GENERATION,0,UINT32_MAX,0);goto done;}","if(prior->generation!=snap.r.generation){fail(&t,FWR_STALE_GENERATION,0,UINT32_MAX,0);goto done;}"),
    ("interchange","ignore-import-hash","else if(expected&&CRYPTO_memcmp(computed,expected_copy,32))","else if(expected&&CRYPTO_memcmp(computed,computed,32))"),
    ("interchange","zero-output-alias","CRYPTO_memcmp(computed,expected_copy,32)","CRYPTO_memcmp(computed,expected,32)"),
    ("interchange","replace-as-create","if(replace)out->destination=atlas_vfat_exchange_replace","if(replace&&0)out->destination=atlas_vfat_exchange_replace"),
    ("interchange","wrong-expected-old-length","dest,dest_name,expected_old,old_n,buf,n);","dest,dest_name,expected_old,old_n-old_n,buf,n);"),
    ("interchange","publish-after-source-error","if(atlas_store_read_file(source,prior,name,buf,AVX_MAX_FILE,&n,&out->source)!=FWR_OK)goto done;","(void)atlas_store_read_file(source,prior,name,buf,AVX_MAX_FILE,&n,&out->source);"),
]
def main():
    with tempfile.TemporaryDirectory() as td:
        for unit,name,before,after in cases:
            src=ROOT/"Software/tools"/("atlas_file_store.c" if unit=="store" else "atlas_vfat_interchange.c")
            s=src.read_text();assert s.count(before)==1,(name,s.count(before))
            path=Path(td)/(name+".c");path.write_text(s.replace(before,after,1))
            p=subprocess.run([sys.executable,str(ROOT/"Tools/test_atlas_vfat_interchange.py"),"--"+unit+"-source",str(path)],capture_output=True,text=True,timeout=120)
            assert p.returncode and "AssertionError" in p.stderr and "CalledProcessError" not in p.stderr,(name,p.stdout,p.stderr)
            print("REJECT",name,flush=True)
    print(f"PASS {len(cases)} compiling interchange mutations rejected")
if __name__=="__main__":main()
