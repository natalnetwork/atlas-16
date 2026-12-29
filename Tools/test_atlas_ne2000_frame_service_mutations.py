#!/usr/bin/env python3
"""Deliberately broken host lane/frame/loop invariants must fail fixtures.

Each mutated source is compiled in a temporary directory, never in the
working tree. Compile failure is not counted as a rejected mutation.
"""
from pathlib import Path
import subprocess
import tempfile
ROOT=Path(__file__).resolve().parents[1]
MOD=ROOT/'Software/tools'
SOURCES=[MOD/f'atlas_ne2000_{name}.c' for name in ('host_driver','packet_runner','lane_service','frame_service','offline_loop')]
CASES=[
 ('wrong-view-consume','lane_service','if(!valid_view(s))return fault(s);','if(false&&!valid_view(s))return fault(s);','lane_service'),
 ('omit-rejected-command-ack','lane_service','s->verdict=r->result;s->phase=ACK;return s->state;','if(r->result==2){s->state=ATLAS_NE_LANE_DONE;return s->state;}s->verdict=r->result;s->phase=ACK;return s->state;','lane_service'),
 ('incorrect-rx-last','frame_service','s->index+1u==s->length','s->index==s->length','frame_rx'),
 ('fabricated-early-prx','frame_service','(s->rx_result.code==7&&!s->rx_result.commit_accepted)','(false&&s->rx_result.code==7&&!s->rx_result.commit_accepted)','frame_rx'),
 ('uncertain-tx-treated-as-success','frame_service','if(outcome==ATLAS_NE_TX_UNCERTAIN){fault(s);return true;}','if(outcome==ATLAS_NE_TX_UNCERTAIN){outcome=ATLAS_NE_TX_DEFINITE_SUCCESS;}','frame_tx'),
 ('handoff-without-snapshot-release','frame_service','if(++s->index==s->length)s->state=ATLAS_NE_FRAME_TX_RELEASE;','if(++s->index==s->length)s->state=ATLAS_NE_FRAME_TX_HANDOFF;','frame_tx'),
 ('duplicate-loop-ticket','offline_loop','desc.ticket<=l->high_ticket','(false&&desc.ticket<=l->high_ticket)','offline_loop'),
 ('consume-busy-rx-queue','offline_loop','if(!atlas_ne_frame_queue_rx(s,l->bytes,l->length,budget))return ATLAS_NE_LOOP_BUSY;','(void)atlas_ne_frame_queue_rx(s,l->bytes,l->length,budget);','offline_loop'),
]

def main():
    with tempfile.TemporaryDirectory(prefix='atlas-ne-mutations-') as tmp:
        d=Path(tmp)
        for name,module,before,after,test in CASES:
            src=MOD/f'atlas_ne2000_{module}.c';text=src.read_text();assert text.count(before)==1,(name,before)
            mutated=d/src.name;mutated.write_text(text.replace(before,after,1));out=d/'mutant'
            files=[mutated if p==src else p for p in SOURCES]
            subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-I',str(MOD),str(ROOT/'Tools'/f'test_atlas_ne2000_{test}.c'),*map(str,files),'-o',str(out)],check=True)
            r=subprocess.run([str(out)],capture_output=True,text=True,timeout=10,cwd=d)
            assert r.returncode!=0 and 'Assertion' in r.stderr and 'failed' in r.stderr,(name,r.returncode,r.stdout,r.stderr)
            print('REJECT',name)
    print(f'PASS {len(CASES)} deliberate frame-lifetime mutations rejected')
if __name__=='__main__':main()
