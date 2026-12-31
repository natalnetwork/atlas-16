"""Executable mutations against real native snapshot ingest vectors."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser();p.add_argument('--native-dump',type=Path,required=True);a=p.parse_args()
    src=(ROOT/'Software/tools/atlas_native_doc_ingest.c').read_text()
    faults=[
      ('unverified-writer','    if(CRYPTO_memcmp(r->writer_digest,s->expected_writer,32))return FWR_BAD_DIGEST;',''),
      ('no-version-replay-check','    if(!r->version||r->version<=s->high_water)return FWR_STALE_TRANSACTION;','    if(!r->version)return FWR_STALE_TRANSACTION;'),
      ('skip-after-read','        if(!same_snapshot(&before,&after)){code=FWR_STALE_TRANSACTION;goto fail;}',''),
      ('skip-before-release','    if(!same_snapshot(&before,&after)){code=FWR_STALE_TRANSACTION;goto fail;}\n    if(s->source.release','    if(s->source.release'),
      ('ignore-padding','(b!=10&&(b<32||b>126)):b!=0','(b!=10&&(b<32||b>126)):0'),
      ('ignore-release','after.active_bank!=before.active_bank||!released(&after)','after.active_bank!=before.active_bank'),
      ('partial-read-host-data','memset(words,0xff,sizeof words);','memset(words,0,sizeof words);'),
      ('ignore-lease','r->ingress.lease!=s->ingress.lease||',''),
    ]
    # The base tests currently exercise boot/owner but a lease mutation
    # needs its own independent mismatch fixture.
    with tempfile.TemporaryDirectory() as d:
        for name,old,new in faults:
            assert src.count(old)==1,(name,src.count(old));path=Path(d)/f'{name}.c';path.write_text(src.replace(old,new,1))
            q=subprocess.run(['python',str(ROOT/'Tools/test_atlas_native_doc_ingest.py'),'--native-dump',str(a.native_dump.resolve()),'--source',str(path)],capture_output=True,text=True,timeout=60)
            if q.returncode==0 or 'AssertionError' not in q.stderr or 'CalledProcessError' in q.stderr:raise AssertionError((name,q.returncode,q.stdout,q.stderr))
            print('REJECT',name,q.stderr.splitlines()[-1])
    print(f'PASS {len(faults)} compiled functional mutants rejected')
if __name__=='__main__':main()
