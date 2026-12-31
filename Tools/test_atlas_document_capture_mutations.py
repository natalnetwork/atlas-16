"""Compile each defect and require real capture integration test failure."""
import subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
src=ROOT/"Software/tools/atlas_document_capture.c"
test=ROOT/"Tools/test_atlas_document_capture.py"
CASES={
    "skip-lease":("g->lease!=s->ingress.lease||",""),
    "skip-owner":("||g->owner!=s->ingress.owner",""),
    "skip-receipt-digest":("&&!CRYPTO_memcmp(a->digest,b->digest,32)",""),
    "skip-receipt-name":("!memcmp(a->image_name,b->image_name,58)&&",""),
    "not-sticky":("s->phase=DOC_REVOKED;","s->phase=DOC_EMPTY;"),
    "offset-not-checked":("if(offset!=s->received)return FWR_BAD_OFFSET;","if(offset!=s->received&&0)return FWR_BAD_OFFSET;"),
    "oversized-append":("!bytes||bytes>ATLAS_FWR_MAX_CHUNK||bytes>s->length-s->received","!bytes||bytes>s->length-s->received"),
    "early-seal":("if(s->received!=s->length)return FWR_INCOMPLETE;","if(s->received!=s->length&&0)return FWR_INCOMPLETE;"),
    "wrong-digest":("s->phase=DOC_SEALED;","s->digest[0]^=1;s->phase=DOC_SEALED;"),
    "read-before-seal":("if(s->phase!=DOC_SEALED)return FWR_INCOMPLETE;","if(s->phase!=DOC_SEALED&&0)return FWR_INCOMPLETE;"),
    "ticket-reuse":("s->ticket=++s->counter;","s->ticket=1;s->counter++;"),
}
def main():
    s=src.read_text()
    with tempfile.TemporaryDirectory() as d:
        for name,(before,after) in CASES.items():
            assert s.count(before)==1,(name,s.count(before))
            path=Path(d)/f"{name}.c";path.write_text(s.replace(before,after))
            r=subprocess.run(["python",str(test),"--source",str(path)],capture_output=True,text=True,timeout=30)
            assert r.returncode!=0 and "AssertionError" in r.stderr and "CalledProcessError" not in r.stderr,(name,r.stdout,r.stderr)
            print("REJECT",name)
    print(f"PASS {len(CASES)} compiling capture mutations rejected")
if __name__=="__main__":main()
